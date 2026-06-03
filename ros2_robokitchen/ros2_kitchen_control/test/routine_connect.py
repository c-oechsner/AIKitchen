#!/usr/bin/env python3
import queue
import re
import threading
from functools import reduce
from queue import Queue

import rclpy
from rclpy.node import Node
from rclpy.publisher import Publisher
from rclpy.subscription import Subscription
from rclpy.service import Service
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor

from elmo_ros.srv import JSONMessages
from kortex_driver.srv import *
from kortex_driver.msg import *
from ros2_kitchen_control.ros2_kitchen_control.routine_mongo_connect import RoutineDB
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32, Int32, Bool, Empty
from ros2_kitchen_control.test.routine_helper_old import *
from kitchen_helpers.tools import logsuccess

AVAILABLE_DEVICES = {
    "robot01": True,
    "robot02": False,
    "carriage01": True,
    "shear01": False,
    "carriage02": False,
    "shear02": False
}

class RoutineConnect(Node):
    def __init__(self, node=False):
        if node:
            super().__init__('robolab_movement')
        
        self.follow_events = None
        self.elmo_pos = {}
        self.elmo_status = {}
        self.elmos_ready = lambda: bool(self.elmo_status) and reduce(lambda r,q: r and q, self.elmo_status.values(), True)
        self.mongo = RoutineDB()

        self.scenario = None

        self.get_logger().info("Getting params ...")
        self.robot_name = self.get_parameter('robot_name').value if self.has_parameter('robot_name') else "my_gen3"
        self.carriage_id = self.get_parameter('carriage_id').value if self.has_parameter('carriage_id') else "1"

        self.joint_limits = {
            0: {'vel': 80, 'acc': 297},
            1: {'vel': 80, 'acc': 297},
            2: {'vel': 80, 'acc': 297},
            3: {'vel': 70, 'acc': 572},
            4: {'vel': 70, 'acc': 572},
            5: {'vel': 70, 'acc': 572}
        }

        # Publishers
        ### robot
        self.stop_pub = self.create_publisher(Empty, f'/{self.robot_name}/in/stop', 10)

        ### elmos
        self.goto_elmos = {}
        self.speed_elmos = {}
        self.calib_elmos = {}
        self.stop_elmos = {}

        self.get_logger().info("Starting ELMO publishers")

        for e in ['lift', 'carriage']:
            self.goto_elmos[f"{e}{self.carriage_id}"] = self.create_publisher(
                Float32, f"/elmo_ros/{self.carriage_id}/{e}/position/set", 10)
            self.speed_elmos[f"{e}{self.carriage_id}"] = self.create_publisher(
                Float32, f"/elmo_ros/{self.carriage_id}/{e}/speed/set", 10)
            self.stop_elmos[f"{e}{self.carriage_id}"] = self.create_publisher(
                Empty, f"/elmo_ros/{self.carriage_id}/{e}/stop", 10)

        # Status
        # robot
        self.robot_base_fb: BaseCyclic_Feedback = None
        self.robot_joints: JointState = None

        self.robot_status = ROSRobotStatus.Idle.value
        self.gripper_status = ROSRobotStatus.Idle.value
        self.gripper_value = {}
        self.robot_paused = False

        # Subscribers
        # robot
        self.get_logger().info("Subscribing to robot ...")
        self.action_topic_sub = self.create_subscription(
            ActionNotification, f"/{self.robot_name}/action_topic", self.cb_action_topic, 10)
        self.last_action_notif_type = None
        self.action_notif_queue = Queue()
        self.action_notif: ActionNotification = ActionNotification()

        self.base_feedback_sub = self.create_subscription(
            BaseCyclic_Feedback, f"/{self.robot_name}/base_feedback", self.get_base_feedback, 10)
        self.joints_sub = self.create_subscription(
            JointState, f"/{self.robot_name}/joint_states", self.handle_joints, 10)

        ### elmos
        self.get_logger().info("Subscribing to ELMO topics")

        for elmo in ["lift", "carriage"]:
            self.get_logger().info(f"Subscribing to {elmo} topics.")
            self.create_subscription(
                Int32, f"/elmo_ros/{self.carriage_id}/{elmo}/status/code", 
                lambda msg, e=elmo: self.handle_elmo_status(msg, f"{e}{self.carriage_id}"), 10)
            self.create_subscription(
                Float32, f"/elmo_ros/{self.carriage_id}/{elmo}/position/get", 
                lambda msg, e=elmo: self.handle_elmo_pos(msg, f"{e}{self.carriage_id}"), 10)
            self.create_subscription(
                Bool, f"/elmo_ros/{self.carriage_id}/{elmo}/calibrate/status", 
                lambda msg, e=elmo: self.handle_calib_status(msg, f"{e}{self.carriage_id}"), 10)
            self.calib_elmos[elmo] = False

        self.get_logger().info("Connecting ELMO Services")
        self.lift_duration = self.create_client(
            JSONMessages, f"/elmo_ros/{self.carriage_id}/lift/duration")
        self.carriage_duration = self.create_client(
            JSONMessages, f"/elmo_ros/{self.carriage_id}/carriage/duration")

        self.get_logger().info("Connecting Kortex Services")
        ### Services
        self.clear_faults = self.create_client(
            Base_ClearFaults, f'/{self.robot_name}/base/clear_faults')
        self.compute_inverse_kinematics = self.create_client(
            ComputeInverseKinematics, f'/{self.robot_name}/base/compute_inverse_kinematics')
        self.execute_action = self.create_client(
            ExecuteAction, f'/{self.robot_name}/base/execute_action')
        self.send_gripper_command = self.create_client(
            SendGripperCommand, f'/{self.robot_name}/base/send_gripper_command')
        self.validate_waypoint_list = self.create_client(
            ValidateWaypointList, f'/{self.robot_name}/base/validate_waypoint_list')
        self.get_measured_gripper_movement = self.create_client(
            GetMeasuredGripperMovement, f'/{self.robot_name}/base/get_measured_gripper_movement')
        self.get_measured_joint_angles = self.create_client(
            GetMeasuredJointAngles, f'/{self.robot_name}/base/get_measured_joint_angles')
        self.read_action = self.create_client(
            ReadAction, f'/{self.robot_name}/base/read_action')
        self.set_cartesian_reference_frame = self.create_client(
            SetCartesianReferenceFrame, f'/{self.robot_name}/control_config/set_cartesian_reference_frame')
        self.activate_publishing_of_action_notification = self.create_client(
            OnNotificationActionTopic, f'/{self.robot_name}/base/activate_publishing_of_action_topic')
        self.get_product_configuration = self.create_client(
            GetProductConfiguration, f'/{self.robot_name}/base/get_product_configuration')
        self.pause_action = self.create_client(
            PauseAction, f'/{self.robot_name}/base/pause_action')
        self.resume_action = self.create_client(
            ResumeAction, f'/{self.robot_name}/base/resume_action')
        self.set_acc_limits = self.create_client(
            SetJointAccelerationSoftLimits, f'/{self.robot_name}/control_config/set_joint_acceleration_soft_limits')

        self.go_clear_faults()
        self.subscribe_to_a_robot_notification()

        self.get_logger().info("Starting routine command subscriber")

        threading.Thread(target=self.update_gripper_thread, daemon=True).start()

        self.set_acceleration_limits()
        logsuccess("Routine Connector Startup finished.")

    def set_acceleration_limits(self):
        default = [297.9380187988281, 297.9380187988281, 297.9380187988281, 572.957763671875, 572.957763671875, 572.957763671875]
        req = SetJointAccelerationSoftLimits.Request()
        req.input.control_mode = Base_ControlMode.ANGULAR_TRAJECTORY
        req.input.joint_acceleration_soft_limits = [x for x in default]
        self.get_logger().info(str(self.set_acc_limits.call(req)))

    def update_gripper_thread(self):
        try:
            while rclpy.ok():
                self.gripper_value = self.get_current_gripper()
                rclpy.sleep(0.05)
        except:
            self.get_logger().error("Could not call gripper service")

    def stop(self):
        self.get_logger().info("Sending stop command")
        self.stop_pub.publish(Empty())
        for e in self.stop_elmos.values():
            e.publish()

    def go_clear_faults(self):
        try:
            self.clear_faults.call_async()
        except Exception as e:
            self.get_logger().error(f"Failed to call ClearFaults: {str(e)}")
            return False
        else:
            self.get_logger().info("Cleared the faults successfully")
            rclpy.sleep(0.1)
            return True

    def get_current_pose(self):
        if self.robot_base_fb is not None:
            return Pose(self.robot_base_fb.base.commanded_tool_pose_x,
                        self.robot_base_fb.base.commanded_tool_pose_y,
                        self.robot_base_fb.base.commanded_tool_pose_z,
                        self.robot_base_fb.base.commanded_tool_pose_theta_x,
                        self.robot_base_fb.base.commanded_tool_pose_theta_y,
                        self.robot_base_fb.base.commanded_tool_pose_theta_z)
        self.get_logger().error("Did not receive base feedback yet.")

    def get_current_joints(self):
        if self.robot_joints is not None:
            angles = []
            for id, v in zip(self.robot_joints.name, np.rad2deg(self.robot_joints.position[:6])):
                angles.append(JointAngle(id, v))

            return JointAngles(joint_angles=angles)

        self.get_logger().error("Did not receive joint information yet.")
        raise Exception("No joint information available")

    def get_current_gripper(self):
        req = GetMeasuredGripperMovement.Request()
        req.input.mode = GripperMode.GRIPPER_POSITION
        res = self.get_measured_gripper_movement.call(req)

        return res.output.finger[0].value

    def get_robot_snapshot(self):
        return RobotSnapshot.create(self.get_current_pose(), self.get_current_joints(), self.gripper_value)

    def get_snapshot(self):
        return Snapshot(joints=self.get_current_joints(),
                        point=self.get_current_pose(),
                        gripper=self.gripper_value,
                        carriage=self.elmo_pos[f"carriage{self.carriage_id}"],
                        lift=self.elmo_pos[f"lift{self.carriage_id}"])

    def subscribe_to_a_robot_notification(self):
        # Activate the publishing of the ActionNotification
        req = OnNotificationActionTopic.Request()
        self.get_logger().info("Activating the action notifications...")
        try:
            self.activate_publishing_of_action_notification.call(req)
        except Exception as e:
            self.get_logger().error(f"Failed to call OnNotificationActionTopic: {str(e)}")
            return False
        else:
            self.get_logger().info("Successfully activated the Action Notifications!")

        rclpy.sleep(1.0)
        return True

    ## Handlers
    def get_base_feedback(self, msg):
        self.robot_base_fb = msg

    def handle_joints(self, msg):
        self.robot_joints = msg

    def cb_action_topic(self, notif: ActionNotification):
        if self.follow_events:
            self.action_notif_queue.put(notif)
        self.last_action_notif_type = notif.action_event

    def handle_routine_request(self, data):
        routine_id = data.data
        self.get_logger().info(f'Received routine id: {routine_id}')

        self.scenario = load_object(KitchenScenario, routine_id)
        self.execute_routine()

    def handle_elmo_status(self, data, device_id):
        self.elmo_status[device_id] = ROSElmoStatus(data.data)

    def handle_elmo_pos(self, data, device_id):
        self.elmo_pos[device_id] = data.data

    def handle_calib_status(self, data, device_id):
        self.calib_elmos[device_id] = data.data

    def wait_for_gripper(self, value, ev: threading.Event = None, tolerance=0.07):
        if not self.gripper_value:
            self.get_logger().info("No gripper values yet")
            rclpy.sleep(0.5)
        while not abs(self.gripper_value - value) < tolerance:
            self.get_logger().info(f"Gripper request {value} reached {self.gripper_value}")
            rclpy.sleep(0.05)

        if ev is not None:
            if not ev.is_set():
                self.get_logger().info(f"Gripper DONE: request {value} reached {self.gripper_value}")
                ev.set()
        return

    def elmos_moving(self):
        return (not self.elmo_status[f'carriage{self.carriage_id}'] in [ROSElmoStatus.Idle,
                                                                        ROSElmoStatus.Idle_Success]) and (
            not self.elmo_status[f'lift{self.carriage_id}'] in [ROSElmoStatus.Idle, ROSElmoStatus.Idle_Success])

    def wait_for_elmos(self, lift, carriage, ev: threading.Event = None):
        while carriage and not abs(self.elmo_pos[f'carriage{self.carriage_id}'] - carriage) <= 0.01:
            rclpy.sleep(0.05)
        self.get_logger().info(f"Carriage reached position {self.elmo_pos[f'carriage{self.carriage_id}']}.")
        while lift and not abs(self.elmo_pos[f'lift{self.carriage_id}'] - lift) <= 0.01:
            rclpy.sleep(0.05)
        self.get_logger().info(f"Lift reached position {self.elmo_pos[f'lift{self.carriage_id}']}.")

        if ev is not None:
            ev.set()
            self.get_logger().info(f"Set elmo event")

    def ang_wp_duration(self, start:JointAngles, goal:JointAngles):
        """
        :return: Minimum time required for an angular movement
        """
        dist = api_angular_distance(start, goal)
        joint = dist.index(max(dist))

        return angular_drive_duration(start.joint_angles[joint].value,
                                      goal.joint_angles[joint].value,
                                      self.joint_limits[joint]['vel'],
                                      self.joint_limits[joint]['acc'])

    def max_angular_distances(self, joint_angles_list: List[JointAngles], from_current=False):
        distances = []
        last = None

        for i, j in enumerate(joint_angles_list):
            current = j

            if i == 0:
                if not from_current:
                    distances.append([1.0 for _ in current.joint_angles])
                    last = current
                    continue
                else:
                    last = self.get_measured_joint_angles().output

            distances.append([abs(x) for x in api_angular_distance(last, current)])
            last = current
        return [max(x) for x in distances]

    def pause_resume_action(self, pause:bool):
        if pause and not self.robot_paused:
            self.get_logger().info("Paused robot.")
            ar = PauseAction.Request()
            self.pause_action.call(ar)
            self.robot_paused = True
        elif not pause and self.robot_paused:
            self.get_logger().info("Resumed robot.")
            ar = ResumeAction.Request()
            self.resume_action.call(ar)
            self.robot_paused = False

    def create_cartesian_waypoint_list(self, pose_list: list, optimal_blending=False, from_current=True):
        waypoint_list = WaypointList()
        waypoint_list.duration = 0.0
        waypoint_list.use_optimal_blending = optimal_blending

        cart_waypoints = []

        for i,p in enumerate(pose_list):
            if i == 0 or i == len(pose_list) - 1:
                cart_waypoints.append(populateCartesianWaypoint(p, blending_radius=0))
            else:
                cart_waypoints.append(populateCartesianWaypoint(p))

        valid_req = ValidateWaypointList.Request()
        valid_req.input = createWaypointList(cart_waypoints)
        valid = self.validate_waypoint_list.call(valid_req)
        if not len(valid.output.trajectory_error_report.trajectory_error_elements) == 0:
            self.get_logger().error(
                f"Could not process waypointlist. Errors:{valid.output.trajectory_error_report.trajectory_error_elements}")
        else:
            return valid.output.optimal_waypoint_list

    def execute_elmo_vals(self, lift: float, carriage: float, reached_event: threading.Event = None):
        if abs(self.elmo_pos[f'carriage{self.carriage_id}'] - carriage) <= 0.02:
            self.get_logger().info('Carriage already at position, no need to move.')
            carriage = None
        if abs(self.elmo_pos[f'lift{self.carriage_id}'] - lift) <= 0.02:
            self.get_logger().info('Lift already at position, no need to move.')
            lift = None

        if not (carriage or lift):
            if reached_event:
                reached_event.set()
            self.get_logger().info("ELMOs done")
            return

        if carriage is not None:
            self.get_logger().info(f"Moving carriage{self.carriage_id} to {carriage}")
            self.goto_elmos[f"carriage{self.carriage_id}"].publish(Float32(data=carriage))
        if lift is not None:
            self.get_logger().info(f"Moving lift{self.carriage_id} to {lift}")
            self.goto_elmos[f"lift{self.carriage_id}"].publish(Float32(data=lift))

        if reached_event is not None:
            threading.Thread(target=self.wait_for_elmos, args=(lift, carriage, reached_event,), daemon=True).start()
        else:
            self.wait_for_elmos(lift, carriage)

    def re_valid(self, traj):
        try:
            res = self.validate_waypoint_list.call(traj)
            return res
        except Exception as e:
            self.get_logger().error(f"Failed to call ValidateWaypointList: {str(e)}")
            rclpy.sleep(1)
            return self.re_valid(traj)

    def execute_robot(self, robo_sub: RobotSubroutine, speed):
        # Implementation of execute_robot method
        pass

    def wait_for_action_end_or_abort(self, handle=None):
        while rclpy.ok():
            if (self.last_action_notif_type == ActionEvent.ACTION_END):
                self.get_logger().info("Received ACTION_END notification")
                self.last_action_notif_type = None
                return True
            elif (self.last_action_notif_type == ActionEvent.ACTION_ABORT):
                self.go_clear_faults()
                self.get_logger().info("Received ACTION_ABORT notification")
                self.last_action_notif_type = None
                return False
            else:
                rclpy.sleep(0.01)

    def sync_with_events(self, robot_event:threading.Event, *sync_events):
        self.action_notif_queue = Queue() # make sure queue is empty
        self.follow_events = True

        while rclpy.ok():
            try:
                notif: ActionNotification = self.action_notif_queue.get(timeout=10)  # to not block endlessly

                if notif.action_event == ActionEvent.ACTION_FEEDBACK and not len(notif.trajectory_info) == 0:
                    tjinfo:TrajectoryInfo = notif.trajectory_info[0]

                    if tjinfo.trajectory_info_type == TrajectoryInfoType.WAYPOINT_REACHED:
                        self.get_logger().info(f"Reached robot waypoint {tjinfo.waypoint_index}")
                        robot_event.set()
                        if not all([e.is_set() for e in sync_events]):  # if others aren't finished yet
                            self.pause_resume_action(pause=True) # pause robot
                            while robot_event.is_set():  # wait until player clears robot
                                rclpy.sleep(0.1)
                                print(".")
                        self.pause_resume_action(pause=False)

                elif notif.action_event == ActionEvent.ACTION_END:
                    self.get_logger().info("Finished Move")
                    self.follow_events = False
                    self.action_notif = None
                    robot_event.set()
                    return

            except queue.Empty:
                self.get_logger().warn("Did not get any action events.")

    def execute_gripper(self, value, reached_event: threading.Event = None, tolerance=0.07):
        if self.gripper_value and abs(self.gripper_value - value) <= tolerance:
            self.get_logger().info("Gripper already at position. No need to move.")
            if reached_event:
                reached_event.set()
            return

        req = SendGripperCommand.Request()
        finger = Finger()
        finger.finger_identifier = 0
        finger.value = value
        req.input.gripper.finger.append(finger)
        req.input.mode = GripperMode.GRIPPER_POSITION

        self.get_logger().info("Sending gripper movement command...")

        try:
            self.send_gripper_command.wait_for_service(timeout=5)
            self.send_gripper_command.call(req)
        except Exception as e:
            self.get_logger().error(f"Failed to call SendGripperCommand: {str(e)}")
        else:
            if reached_event:
                threading.Thread(target=self.wait_for_gripper, args=(value, reached_event,), daemon=True).start()
            else:  # blocking
                self.wait_for_gripper(value)

    def check_robot_status_and_run(self, subroutine, speed):
        try:
            if self.robot_status == ROSRobotStatus.Idle.value:
                self.robot_status = ROSRobotStatus.Moving.value
                self.get_logger().info("Executing robot subroutine.")
                self.execute_robot(subroutine, speed)
            else:
                self.get_logger().warn("Robot is not idle. Waiting for it to finish...")
                while self.robot_status != ROSRobotStatus.Idle.value:
                    rclpy.sleep(1)
                self.robot_status = ROSRobotStatus.Moving.value
                self.get_logger().info("Executing robot subroutine.")
                self.execute_robot(subroutine, speed)
        except Exception as e:
            self.get_logger().error(f"Error while executing robot subroutine: {str(e)}")
            return False
        else:
            return True
        finally:
            self.robot_status = ROSRobotStatus.Idle.value
            self.get_logger().info("Robot status reset to Idle.")

    def execute_routine(self):
        if not self.scenario:
            self.get_logger().warn("No routine loaded. Nothing to execute")
            return

        for i, sr in enumerate(self.scenario.routines):
            self.get_logger().info("Starting subroutine %s" % i)

            speed = sr.speed

            if sr.robot_subroutine and sr.use_first_gripper:
                self.get_logger().info("Moving Gripper at start of robot subroutine.")
                self.execute_gripper(sr.robot_subroutine.gripper[0])
            if sr.elmo_subroutine:
                self.execute_elmo(sr.elmo_subroutine, speed)

            if not sr.elmo_robot_parallel:
                self.get_logger().info("Waiting for elmos to finish")
                self.wait_for_elmos()

            if sr.robot_subroutine:
                suc = self.check_robot_status_and_run(sr.robot_subroutine, speed)

            if sr.elmo_robot_parallel:
                self.get_logger().info("Waiting for elmos to finish")
                self.wait_for_elmos()

            if sr.use_last_gripper and sr.robot_subroutine:
                self.get_logger().info("Moving Gripper at end of robot subroutine.")
                self.execute_gripper(sr.robot_subroutine.gripper[-1])

        self.get_logger().info("Routine execution finished.")

def main(args=None):
    rclpy.init(args=args)
    rc = RoutineConnect(node=True)
    try:
        rclpy.spin(rc)
    except KeyboardInterrupt:
        pass
    finally:
        rc.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main() 