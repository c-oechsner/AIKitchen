#! /usr/bin/env python3
import math
import json
import time
import queue
import os
import yaml

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from ament_index_python.packages import get_package_share_directory

from rclpy.qos import QoSProfile, QoSDurabilityPolicy, QoSReliabilityPolicy, QoSHistoryPolicy
from std_msgs.msg import Int32, Float32, String, Bool, Empty
from std_srvs.srv import Empty as EmptySrv
# from elmo.srv import JSONMessages

from elmo.elmo_comm import ElmoComm

class ElmoROS(Node):
    def __init__(self):
        super().__init__(f'elmo_node')
        self.declare_parameter('element')
        self.declare_parameter('carriage_id')
        element = self.get_parameter('element').get_parameter_value().string_value
        carriage_id = self.get_parameter('carriage_id').get_parameter_value().integer_value
    
        self.update_frequency = 0.1
        self.carriage_id = carriage_id
        self.element = element

        # Load config from YAML
        self.config, self.config_status, self.elmo_status = self.load_config()
        # self.get_logger().info(f"Loaded config: {self.config}")

        # Parameter validation
        self.get_logger().info(f"Initializing ElmoROS for carriage_id: {carriage_id}, element: {element}")
        
        if f"{carriage_id}" not in self.config:
            self.get_logger().error(f"Carriage ID {carriage_id} not found in config.")
            rclpy.shutdown()
            return
        
        if f"ip_{element}" not in self.config[f"{carriage_id}"]:
            self.get_logger().error(f"Configuration for {element} not found in config.")
            rclpy.shutdown()
            return
        
        self.ip = self.config[f"{carriage_id}"][f"ip_{element}"]
        self.port = self.config[f"{carriage_id}"][f"port_{element}"]
        self.get_logger().info(f"Initialized with IP: {self.ip} and Port: {self.port}")

        self.config_defaults = self.config["defaults"][element]
        self.get_logger().debug(f"Config Defaults: {self.config_defaults}")

        self.elmo_communication = ElmoComm(self.ip, self.port)
        self.cmd_q = queue.Queue()

        self.current_position = None
        self.planned_position = None
        self.current_velocity = None
        self.is_calibrating = False
        self.received_stop_while_calibrating = False

        elmo_qos = QoSProfile(
            depth=10,
            history=QoSHistoryPolicy.KEEP_LAST,
            durability=QoSDurabilityPolicy.TRANSIENT_LOCAL,
            reliability=QoSReliabilityPolicy.RELIABLE
        )
        
        self.calibrated = False
        self.status_pub = self.create_publisher(String, f'/elmo/id{carriage_id}/{element}/status', elmo_qos)
        self.status_code_pub = self.create_publisher(Int32, f'/elmo/id{carriage_id}/{element}/status/code', elmo_qos)
        self.position_pub = self.create_publisher(Float32, f'/elmo/id{carriage_id}/{element}/position/get', elmo_qos)
        self.current_speed_pub = self.create_publisher(Float32, f'/elmo/id{carriage_id}/{element}/speed/get', elmo_qos)
        self.current_velocity_pub = self.create_publisher(Float32, f'/elmo/id{carriage_id}/{element}/velocity/get', elmo_qos)
        self.is_calibrated_pub = self.create_publisher(Bool, f'/elmo/id{carriage_id}/{element}/calibrate/status', elmo_qos)

        self.create_subscription(Float32, f'/elmo/id{carriage_id}/{element}/position/set', self.on_set_position, 10)
        self.create_subscription(Float32, f'/elmo/id{carriage_id}/{element}/speed/set', self.on_set_speed, 10)
        self.create_subscription(Empty, f'/elmo/id{carriage_id}/{element}/stop', self.on_stop, 10)
        self.create_subscription(Int32, f'/elmo/id{carriage_id}/{element}/calibrate', self.on_calibrate, 10)
        self.create_subscription(String, '/robot_fault', self.handle_fault, 10)

        # self.create_service(JSONMessages, f'/elmo/id{carriage_id}/{element}/duration', self.get_duration)

        self.timer = self.create_timer(self.update_frequency, self.update_loop)

        self.init_elmo_values()
        self.set_speed(0.7)

        self.get_logger().info(f"ElmoROS for {element} initialized successfully.")

    def load_config(self):
        try:
            config_path = os.path.join(
                get_package_share_directory('elmo'),
                'config',
                'elmo_config.yaml'
            )
            with open(config_path, 'r') as f:
                full_config = yaml.safe_load(f)
                
                if "CONFIG" not in full_config:
                    self.get_logger().error("CONFIG not found in elmo_config.yaml")
                    return None, None, None
                if "CONFIG_STATUS" not in full_config:
                    self.get_logger().error("CONFIG_STATUS not found in elmo_config.yaml")
                    return None, None, None
                if "ELMO_STATUS" not in full_config:
                    self.get_logger().error("ELMO_STATUS not found in elmo_config.yaml")
                    return None, None, None
                
                return full_config["CONFIG"], full_config["CONFIG_STATUS"], full_config["ELMO_STATUS"]
        except Exception as e:
            self.get_logger().error(f"Failed to load config: {e}")
            return None, None, None

    def init_elmo_values(self):
        self.get_logger().info("Initializing Elmo values...")
        self.get_logger().debug(f"Config Defaults: {self.config_defaults} {self.config_defaults["speed_default"]}")
        succ, _ = self.send_command("SP[1]=%s" % self.config_defaults["speed_default"])
        if succ:
            succ, _ = self.send_command("AC=%s" % self.config_defaults["acc"])
        if succ:
            succ, _ = self.send_command("SD=%s" % self.config_defaults["stop"])
        if succ:
            succ, _ = self.send_command("DC=%s" % self.config_defaults["dec"])
        if succ:
            succ, _ = self.send_command("MO=1")


    def update_loop(self):
        if not self.cmd_q.empty():
            cmd = self.cmd_q.get()
            # self.get_logger().info(f"Sending command: {cmd}")
            self.send_command(cmd)
        else:
            self.publish_position()
            self.publish_velocity()
            self.publish_state()
            self.publish_calibration_status()

    def send_command(self, cmd: str):
        succ, res = self.elmo_communication.send(cmd)
        return succ, res

    def counts_to_meter(self, counts):
        if self.element == "lift":
            counts = counts - self.config_defaults["position_min"]
            counts = counts / 100000000
            
            a = 0.7240023129376463
            b = 2.782180389779988
            c = 0.19460716851637888
            d = -0.1339841110668424
            meter = a * math.sin(b * (counts+c)) + d

            return meter

        elif self.element == "carriage":  # only valid for length of kitchen side
            return float(counts) / self.config_defaults['count_to_meter']

    def meter_to_counts(self, meter: float):        
        if self.element == "lift":
            # meter = meter - 0.237603 # offset
            self.get_logger().info(f"{self.element} - Convert {meter}m to counts with config defaults: position_min: {self.config_defaults["position_min"]} position_max: {self.config_defaults["position_max"]}")
            a = 0.7240023129376463
            b = 2.782180389779988
            c = 0.19460716851637888
            d = -0.1339841110668424

            if meter <= 0:   
                return self.config_defaults["position_min"]
            try:
                counts = math.asin((meter - d) / a) / b -c
                
                counts = counts * 100000000
                counts = counts + self.config_defaults["position_min"]
                return counts
            except ValueError:
                if ((meter - d) / a) >= 1:
                    return self.config_defaults["position_max"]
                else:
                    self.get_logger().error(f"{self.element} - Could not convert {meter}m to counts")
                    return None

        elif self.element == "carriage":
            return meter * self.config_defaults['count_to_meter']

    def on_set_position(self, msg: Float32):
        meter = msg.data
        self.get_logger().info(f"{self.element} - Moving to {meter}m")
        pp = self.meter_to_counts(meter)
        if (pp == None):
            self.get_logger().error(f"{self.element} - Could not convert {meter}m to counts")
            return

        self.planned_position = pp
        self.get_logger().info(f"{self.element} - Moving to {self.planned_position} counts from {self.current_position} counts")
            

        # if ("position_min" in self.config_defaults):
        #     if (self.config_defaults['position_min'] > self.planned_position):
        #         rospy.logwarn(f"{self.element} - Hit Limits. Min: {self.config_defaults['position_min']} requested {self.planned_position}")

        #     self.planned_position = max(self.planned_position, self.config_defaults["position_min"])

        # if ("position_max" in self.config_defaults):
        #     if (self.config_defaults['position_max'] < self.planned_position):
        #         rospy.logwarn(f"{self.element} - Hit Limits. Max: {self.config_defaults['position_max']} requested {self.planned_position}")

        #     self.planned_position = min(self.planned_position, self.config_defaults["position_max"])

        self.cmd_q.put(f"PA={int(self.planned_position)}")
        self.cmd_q.put("BG[1]")


    def on_set_speed(self, msg: Float32):
        self.set_speed(msg.data)

    def set_speed(self, percentage):
        self.speed_target = percentage
        speed = int(self.config_defaults['speed_min'] + percentage * (
            self.config_defaults['speed_max'] - self.config_defaults['speed_min']))
        self.cmd_q.put(f"SP[1]={speed}")
        self.get_logger().info(f"Set speed to {speed} (counts)")

    def on_stop(self, msg=None):
        self.get_logger().info("Stop requested")
        self.cmd_q.put("ST")

    def on_calibrate(self, msg: Int32):
        self.get_logger().info(f"{self.element} - Calibrating Initiated")
        
        self.on_stop()
        self.is_calibrating = True
        old_position = self.publish_position()
        self.toggle_motor(True)

        if (self.element == "lift"):
            self.get_logger().info(f"{self.element} - Moving to min limit {self.get_min_limit()}")
            self.get_logger().info(f"{self.element} - Moving to max limit {self.get_max_limit()}")
            
            while not self.get_min_limit():
                if self.received_stop_while_calibrating:
                    self.received_stop_while_calibrating = False
                    self.get_logger().warning(f"{self.element} - Calibration interrupted")
                    return

                position_current = self.publish_position()
                
                position_new = position_current - 1000000
                self.send_command(f"PA={position_new}")
                self.send_command("BG[1]")

                #while abs(self.publish_velocity()) >= self.config_defaults["speed_threshold"]:
                #    self.get_logger().info("Moving")
                #    rclpy.spin_once(self, timeout_sec=0.1)
            
            

                # self.get_logger().info(f"{self.element} - Moving to min limit {self.get_min_limit()}")
                # self.get_logger().info(f"{self.element} - Moving to max limit {self.get_max_limit()}")

            # stop motor
            # self.toggle_motor(False)

            # Write new zero position
            # succ, value = self.send_command(f"PX=0")
            # if succ == False:
            #     self.get_logger().error(f"{self.element} - Could not write new zero position")
            #     return
            # self.get_logger().info(f"{self.element} - Writing new zero position")

            # Start motor
            # self.toggle_motor(True)

            # Save new zero position            
            position_current = self.publish_position()
            self.config_defaults["position_min"] = self.publish_position()
            self.get_logger().info(f"Got upper limit {self.config_defaults['position_min']} counts")

            while not self.get_max_limit():
                self.get_logger().info(f"{self.element} - Moving to max limit {self.get_max_limit()}")
                if self.received_stop_while_calibrating:
                    self.received_stop_while_calibrating = False
                    self.get_logger().warning(f"{self.element} - Calibration interrupted")
                    return

                position_current = self.publish_position()
                position_new = position_current + 1000000
                self.send_command(f"PA={position_new}")
                self.send_command("BG[1]")

                self.get_logger().info(f"{self.element} - Moving to {position_new} counts from {position_current} counts")

                #while abs(self.publish_velocity()) >= self.config_defaults["speed_threshold"]:
                #    self.get_logger().info(f"Moving {abs(self.publish_velocity()) >= self.config_defaults["speed_threshold"]}")
                #    self.get_logger().info(f"Moving to {position_new} counts from {position_current} counts, velocits {self.publish_velocity()}")
                #    self.get_logger().info("before spin")
                #    rclpy.spin_once(self, timeout_sec=0.1)
                #    self.get_logger().info("next iteration")

                #print("continue")
                # self.get_logger().info(f"{self.element} - Moving to min limit {self.get_min_limit()}")
                # self.get_logger().info(f"{self.element} - Moving to max limit {self.get_max_limit()}")

            self.publish_position()
            self.config_defaults["position_max"] = self.publish_position()
            self.get_logger().info(f"Got lower limit {self.config_defaults['position_max']} counts")

            # return to old position
            self.get_logger().info(f"{self.element} - Returning to old position {old_position} counts")
            self.send_command(f"PA={int(old_position)}")
            self.send_command("BG[1]")

        elif (self.element == "carriage"):            
            self.toggle_motor(False)
            self.send_command("PX=0")  # this in case the counter is near allowed limits
            self.toggle_motor(True)

            direction = msg.data

            self.get_logger().info(f"{self.element} - Calibrating -- direction: {direction}")

            count = 0
            start_time = time.time()
            self.send_command(f"JP[1]={direction*self.config_defaults['speed_max']*0.1}")
            self.send_command("BG[1]")
            hit_switch = False

            while time.time() - start_time < 10:
                if self.received_stop_while_calibrating:
                    self.received_stop_while_calibrating = False
                    self.get_logger().warn(f"{self.element} - Calibration interrupted")
                    self.on_stop()   
                    return
                
                if self.get_min_limit():
                    hit_switch = True
                    self.get_logger().info(f"{self.element} - Zero switch hit")                                     
                    break

                rclpy.spin_once(self, timeout_sec=0.05)
            
            self.on_stop()   

            if hit_switch:
                self.toggle_motor(False)
                self.send_command("PX=0")
                self.toggle_motor(True)
                self.calibrated = True
                self.publish_calibration_status()
                self.get_logger().info(f"{self.element} - Calibration finished")
            else:
                self.get_logger().error(f"{self.element} - Could not find min limit")
                self.calibrated = False
                self.publish_calibration_status()
                
        self.send_command("PA=0")


    def is_servo_enabled(self):
        succ, value = self.send_command(f"SO")
        if succ == False:
            self.get_logger().error(f"{self.element} - Could not get servo status")
            return False, None
        
        if int(value) == 1:
            return True, True
        else:
            return True, False

    def get_min_limit(self):
        if self.element == "carriage":
            succ, value = self.send_command(f"IB[{self.config_defaults['commands']['limit_zero_IB']}]")
        elif self.element == "lift":
            succ, value = self.send_command(f"IB[{self.config_defaults['commands']['limit_min_IB']}]")
        else:
            self.get_logger().error(f"{self.element} - Could not get min limit")
            return True

        if succ == False:
            self.get_logger().error(f"{self.element} - Could not get min limit")
            return True

        if value == "0":
            return False
        else:
            return True
        
    def get_max_limit(self):
        self.get_logger().debug(f"{self.element} - Getting max limit")
        succ, value = self.send_command(f"IB[{self.config_defaults['commands']['limit_max_IB']}]")
        if succ == False:
            self.get_logger().error(f"{self.element} - Could not get max limit")
            return True
        self.get_logger().debug(f"{self.element} - Max limit hit: {value}")
        if value == "0":
            return False
        else:
            return True

    def publish_position(self):
        succ, position_str = self.send_command("PX")

        if not succ:
            self.get_logger().error(f"{self.element} - Could not get position")
            return
            
        try:
            current_position = float(position_str)
        except ValueError:
            self.get_logger().error(f"{self.element} - Position is not a number: {position_str}")
            return
            
        self.current_position = current_position

        meter = self.counts_to_meter(self.current_position)
        self.position_pub.publish(Float32(data=meter))
        
        return self.current_position


    def publish_velocity(self):
        succ, velocity_str = self.send_command("VX")

        if not succ:
            self.get_logger().error(f"{self.element} - Could not get velocity")
            return

        try:
            current_velocity = float(velocity_str)
        except ValueError:
            self.get_logger().error(f"{self.element} - Velocity is not a number: {velocity_str}")
            return

        self.current_velocity = current_velocity
        self.current_velocity_pub.publish(Float32(data=current_velocity))
        return self.current_velocity


    def publish_state(self):
        if self.current_velocity and self.current_position:        
            if abs(self.current_velocity) > 5000:
                status_code = self.elmo_status["Moving"]
            elif self.planned_position:
                if abs(self.planned_position - self.current_position) < self.config_defaults["position_tolerance"]:
                    status_code = self.elmo_status["Idle_Success"]
                else:
                    # movement has been interrupted
                    status_code = self.elmo_status["Moving"]
            else:
                status_code = self.elmo_status["Idle"]
        else:
            status_code = -1
        
        status = {}
        status["element"] = self.element
        status["status"] = [a[0] for a in self.elmo_status.items() if a[1] == status_code][0]
        if (self.current_position != None):
            status["position"] = self.counts_to_meter(self.current_position)
        else:
            status["position"] = None
        if (self.planned_position != None):
            status["position_target"] = self.counts_to_meter(self.planned_position)
        else:
            status["position_target"] = None

        if (self.element == "lift"):
            status["range_min_reached"] = self.get_min_limit()
            status["range_max_reached"] = self.get_max_limit()
        elif (self.element == "carriage"):
            status["range_min_reached"] = self.get_min_limit()

        status["velocity"] = self.current_velocity
        status["speed"] = self.speed_target

        status["config_defaults"] = self.config_defaults

        self.status_pub.publish(String(data=json.dumps(status)))
        self.status_code_pub.publish(Int32(data=status_code))

        return status

    def toggle_motor(self, enable: bool):
        # toggle motor state
        succ = False
        while succ == False:
            succ, value = self.send_command(f"MO={1 if enable else 0}")
            self.get_logger().info(f"{self.element} - {"Starting" if enable else "Stopping"} motor")

        # Check servo
        time.sleep(1)        
        while True:
            succ, servo_state = self.is_servo_enabled()
            if servo_state == enable:
                break 
            time.sleep(1)
    
    def is_moving(self):
        return self.current_velocity is not None and abs(self.current_velocity) > 5000

    def publish_calibration_status(self):
        self.is_calibrated_pub.publish(Bool(data=self.calibrated))

    def handle_fault(self, msg: String):
        faults = json.loads(msg.data)
        if faults['master_fault']:
            self.send_command('ST')

    def get_duration(self, data):
        pos = json.loads(data.request)
        start_pos = float(pos["start"])
        end_pos = float(pos["end"])
        # speed_perc = float(pos["speed"])
        self.get_logger().info(f"Received Distance Request from {start_pos} to {end_pos}")

        t = elmo_helper.time_to_move(self.meter_to_counts(start_pos), self.meter_to_counts(end_pos), self.element, self.speed_target)

        return JSONMessagesResponse(str(t))



def main(args=None):
    rclpy.init(args=args)
    elmo_node = ElmoROS()

    try:
        rclpy.spin(elmo_node)
    except (KeyboardInterrupt, ExternalShutdownException):
        elmo_node.get_logger().info('Subscriber stopped.')
    finally:
        elmo_node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
