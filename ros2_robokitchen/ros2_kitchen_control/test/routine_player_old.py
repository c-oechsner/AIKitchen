#!/usr/bin/env python3
import json
import threading
import rclpy
from rclpy.node import Node
from rclpy.service import Service
from rclpy.publisher import Publisher
from rclpy.subscription import Subscription
from std_msgs.msg import String
from kitchen_helpers.srv import JSONMessages
from kitchen_helpers.tools import get_json_service, logsuccess
from routine_connect import RoutineConnect
from routine_helper_old import *

class RoutinePlayer(Node):
    def __init__(self, rc=None):
        super().__init__('routine_player')
        self.rc = RoutineConnect()
        self.response_received = self.create_publisher(String, "routine/play/response", 10)
        self.scenario = []
        self.robot_paused = False

        # Create subscribers and services
        self.get_logger().debug("Starting routine command subscriber")
        self.create_subscription(String, "routine/play/id", self.handle_routine_request, 10)
        self.create_service(JSONMessages, "routine/play/routine", self.play_direct)

        # Services
        self.get_by_id = get_json_service('/routines/database/by_id')
        logsuccess("Routine Player Startup finished.")

    def play_direct(self, request, response):
        self.scenario = SimpleScenario(**json.loads(request.request)).get_snap_list()
        res = self.execute_routine2()
        if res:
            response.response = json.dumps({'success':True})
        return response

    def pub_success(self, success:bool):
        msg = String()
        msg.data = json.dumps({"success": success})
        self.response_received.publish(msg)

    def handle_routine_request(self, msg):
        if len(msg.data) > 0:
            try:
                req_id = json.loads(msg.data)['id']
            except ValueError:
                self.get_logger().error('Not a valid JSON with field "id".')
                self.pub_success(False)
            else:
                self.get_logger().info(f'Received routine id: {req_id}')
                load = json.loads(self.get_by_id.call(json.dumps({'id':req_id})).response)
                self.scenario = SimpleScenario(**load['result']).get_snap_list()
                self.get_logger().info(f"Loaded loading scenario {req_id}.")

        self.execute_routine2()
        return JSONMessages.Response(json.dumps({'success':True}))

    def execute_routine2(self):
        if not self.rc.elmos_ready():
            self.get_logger().error("ELMO Devices not calibrated. Not executing.")
            self.response_received.publish(json.dumps({"success":False}))
            return

        if not self.scenario:
            self.get_logger().warn("No routine loaded. Nothing to execute")
            self.response_received.publish(json.dumps({"success":False}))
            return

        joints = [s.joints for s in self.scenario]
        joints = repair_wlp(joints)

        jointWaypoints = []
        liftWaypoints = []
        carriageWaypoints = []
        gripperWaypoints = []

        last = self.rc.get_current_joints()
        for i, step in enumerate(self.scenario):
            # start a new waypointlist every time the robot does not move
            close = all_close(last, joints[i], tolerance=0.1)
            if i == 0 or close:
                jointWaypoints.append([])
                liftWaypoints.append([])
                carriageWaypoints.append([])
                gripperWaypoints.append([])

            if not close:
                jointWaypoints[-1].append(joints[i])

            liftWaypoints[-1].append(self.scenario[i].lift)
            carriageWaypoints[-1].append(self.scenario[i].carriage)
            gripperWaypoints[-1].append(self.scenario[i].gripper)

            if close:
                jointWaypoints.append([])
                liftWaypoints.append([])
                carriageWaypoints.append([])
                gripperWaypoints.append([])

            last = joints[i]

        for k,jointlist in enumerate(jointWaypoints):
            wpl = self.rc.create_angular_waypoint_list(jointlist)
            self.get_logger().info(f"robot points {len(wpl.waypoints)} lift points{len(liftWaypoints[k])}")

            robot_step_event = threading.Event()
            elmo_step_event = threading.Event()
            gripper_step_event = threading.Event()

            try:
                if len(wpl.waypoints) > 0:
                    req = createWaypointlistRequest(wpl)
                    robot_step_thread = threading.Thread(target=self.rc.sync_with_events,
                                                         args=(robot_step_event, elmo_step_event, gripper_step_event,),
                                                         daemon=True)
                    robot_step_thread.start()

                    self.get_logger().info("Executing Robot trajectory...")
                    self.rc.execute_action(req)

                for s in range(len(liftWaypoints[k])):
                    if len(wpl.waypoints) < 1:
                        robot_step_event.set()
                    self.get_logger().info(f"At waypoint {s} of {len(liftWaypoints[k])}")

                    self.get_logger().info("Starting gripper and elmos")
                    self.rc.execute_elmo_vals(liftWaypoints[k][s], carriageWaypoints[k][s], elmo_step_event)
                    self.rc.execute_gripper(gripperWaypoints[k][s], gripper_step_event)

                    self.get_logger().info("Waiting for devices to finish.")

                    while not all([e.is_set() for e in [elmo_step_event, gripper_step_event, robot_step_event]]):
                        rclpy.sleep(0.1)
                    elmo_step_event.wait()
                    gripper_step_event.wait()
                    robot_step_event.wait()

                    self.get_logger().info("Devices finished.")

                    elmo_step_event.clear()
                    gripper_step_event.clear()
                    robot_step_event.clear()

                if len(wpl.waypoints) > 0:
                    self.get_logger().info("Waiting for robot to finish.")
                    robot_step_thread.join()

            except Exception as e:
                self.get_logger().error(f"Failed to call Execute Waypoint trajectory: {str(e)}")

        self.get_logger().info("Routine execution finished.")
        self.response_received.publish(json.dumps({"success":True}))
        return True

def main(args=None):
    rclpy.init(args=args)
    rp = RoutinePlayer()
    try:
        rclpy.spin(rp)
    except KeyboardInterrupt:
        pass
    finally:
        rp.rc.stop()
        rp.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
