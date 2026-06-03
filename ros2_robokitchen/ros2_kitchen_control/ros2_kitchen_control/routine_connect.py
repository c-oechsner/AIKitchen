#!/usr/bin/env python3
from functools import reduce
import time
import threading
from typing import List, Optional
from rclpy.qos import QoSProfile, QoSDurabilityPolicy, QoSReliabilityPolicy, QoSHistoryPolicy

import rclpy
from rclpy.action import ActionClient
from rclpy.callback_groups import ReentrantCallbackGroup
from builtin_interfaces.msg import Duration

from control_msgs.action import GripperCommand
from control_msgs.action import FollowJointTrajectory
from example_interfaces.srv import Trigger
from rclpy.callback_groups import ReentrantCallbackGroup


from ros2_kitchen_control.routine_mongo_connect import RoutineDB
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32, Int32, Bool, Empty
from std_msgs.msg import Empty as EmptyMsg
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from ros2_kitchen_control.routine_helper import *
from queue import Queue, Empty
from ros2_kitchen_control.service_nodes import *


AVAILABLE_DEVICES = {
    "robot01": True,
    "robot02": False,
    "carriage01": True,
    "shear01": True,
    "carriage02": False,
    "shear02": False,
}


class RoutineConnect(Node):
    def __init__(self):
        super().__init__('routine_connect')
        
        self.milestones = Queue()
        self.milestones_gripper = Queue()

        # self.declare_parameter("joints", rclpy.Parameter.Type.STRING_ARRAY)
        # self.declare_parameter("joint_controller_name", "joint_trajectory_controller")

        # joint_controller_name = self.get_parameter("joint_controller_name").value
        # joint_publish_topic = "/" + joint_controller_name + "/" + "joint_trajectory"
        # self.joint_publisher_ = self.create_publisher(JointTrajectory, joint_publish_topic, 1)

        self.arm_action_client = get_robot_service(self)
        self.gripper_client = get_gripper_service(self)

        # Fault client: same callback group, non-blocking at startup
        self.fault_client = self.create_client(
            Trigger, "/fault_controller/reset_fault"
        )
        if not self.fault_client.wait_for_service(timeout_sec=0.0):
            self.get_logger().info(
                "Waiting for /fault_controller/reset_fault; continuing without blocking."
            )

        self.follow_events = None
        self.elmo_pos = {}
        self.elmo_status = {}
        self.elmos_ready = lambda: bool(self.elmo_status) and reduce(
            lambda r, q: r and q, self.elmo_status.values(), True
        )

        self.scenario = None

        self.get_logger().info("Getting params ...")
        self.robot_name = (
            self.get_parameter("robot_name").value
            if self.has_parameter("robot_name")
            else "my_gen3"
        )
        self.carriage_id = (
            self.get_parameter("carriage_id").value
            if self.has_parameter("carriage_id")
            else "id1"
        )

        ## see kinova gen3 manual for more info, here is in rad
        self.joint_limits = {
            0: {"vel": 1.39, "acc": 5.2},
            1: {"vel": 1.39, "acc": 5.2},
            2: {"vel": 1.39, "acc": 5.2},
            3: {"vel": 1.22, "acc": 10.0},
            4: {"vel": 1.22, "acc": 10.0},
            5: {"vel": 1.22, "acc": 10.0},
        }

        # check joints
        self.joint_names = [
            "joint_1",
            "joint_2",
            "joint_3",
            "joint_4",
            "joint_5",
            "joint_6",
        ]
        # self.joint_names = self.get_parameter("joints").value
        # if self.joints is None or len(self.joints) == 0:
        #     raise Exception('"joints" parameter is not set!')

        # Publishers
        ### robot
        self.stop_pub = self.create_publisher(
            EmptyMsg, f"/{self.robot_name}/in/stop", 10
        )

        ### elmos
        self.goto_elmos = {}
        self.speed_elmos = {}
        self.calib_elmos = {}
        self.stop_elmos = {}

        self.get_logger().info("Starting ELMO publishers")

        # create quality profile for subscribers
        elmo_qos = QoSProfile(
            depth=10,
            history=QoSHistoryPolicy.KEEP_LAST,
            durability=QoSDurabilityPolicy.TRANSIENT_LOCAL,
            reliability=QoSReliabilityPolicy.RELIABLE
        )

        for e in ["lift", "carriage"]:
            self.goto_elmos[f"{e}{self.carriage_id}"] = self.create_publisher(
                Float32, f"/elmo/{self.carriage_id}/{e}/position/set", 10
            )
            self.speed_elmos[f"{e}{self.carriage_id}"] = self.create_publisher(
                Float32, f"/elmo/{self.carriage_id}/{e}/speed/set", 10
            )
            self.stop_elmos[f"{e}{self.carriage_id}"] = self.create_publisher(
                EmptyMsg, f"/elmo/{self.carriage_id}/{e}/stop", 10
            )

        # Status
        # robot
        self.robot_joints = JointState()
        self.robot_status = ROSRobotStatus.Idle.value
        self.gripper_status = ROSRobotStatus.Idle.value
        self.gripper_value = None
        self.robot_paused = False
        self.gripper_success = None
        self.arm_success = None

        # Subscribers
        # robot
        self.get_logger().info("Subscribing to robot ...")
        self.joints_sub = self.create_subscription(
            JointState, "/joint_states", self.handle_joints, 10
        )

        ### elmos
        self.get_logger().info("Subscribing to ELMO topics")
        
        for elmo in ["lift", "carriage"]:
            self.get_logger().info(f"Subscribing to {elmo} topics.")
            self.create_subscription(
                Int32, f"/elmo/{self.carriage_id}/{elmo}/status/code",
                lambda msg, e=elmo: self.handle_elmo_status(msg, f"{e}{self.carriage_id}"), 10)
            self.create_subscription(
                Float32, f"/elmo/{self.carriage_id}/{elmo}/position/get",
                lambda msg, e=elmo: self.handle_elmo_pos(msg, f"{e}{self.carriage_id}"), 10)
            self.create_subscription(
                Bool, f"/elmo/{self.carriage_id}/{elmo}/calibrate/status",
                lambda msg, e=elmo: self.handle_calib_status(msg, f"{e}{self.carriage_id}"), 10)
            self.calib_elmos[elmo] = False
        
        # self.get_logger().info("Connecting ELMO Services")
        # self.lift_duration = self.create_client(
        #     JSONMessages, f"/elmo/{self.carriage_id}/lift/duration")
        # self.carriage_duration = self.create_client(
        #     JSONMessages, f"/elmo/{self.carriage_id}/carriage/duration")
        
        # self.get_logger().info("Connecting Kortex Services")
        # ### Services
        #
        # threading.Thread(target=self.update_gripper_thread, daemon=True).start()

        # Robot step sync (based on feedback time_from_start -> waypoint index)
        self._traj: Optional[JointTrajectory] = None
        self._step_cv = threading.Condition()
        self._current_step: int = -1  # last reached waypoint index


        logsuccess("Routine Connector Startup finished.")
    
    def handle_elmo_status(self, data, device_id):
        self.elmo_status[device_id] = ROSElmoStatus(data.data)

    def handle_elmo_pos(self, data, device_id):
        #self.get_logger().info(f"ELMO {device_id} position: {data.data}")
        self.elmo_pos[device_id] = data.data
    
    def get_current_lift(self):
        while f"lift{self.carriage_id}" not in self.elmo_pos:
            rclpy.spin_once(self, timeout_sec=0.05)
        return self.elmo_pos[f"lift{self.carriage_id}"]

    def get_current_carriage(self):
        while f"carriage{self.carriage_id}" not in self.elmo_pos:
            rclpy.spin_once(self, timeout_sec=0.05)
        return self.elmo_pos[f"carriage{self.carriage_id}"]

    def handle_calib_status(self, data, device_id):
        self.calib_elmos[device_id] = data.data

    def wait_for_elmos(self, lift, carriage, ev: threading.Event = None):
        # TODO: check first if drive is in error state

        # Wait for carriage to reach target (if a target was provided)
        while carriage and not (abs(self.elmo_pos[f'carriage{self.carriage_id}'] - carriage) <= 0.01):
            time.sleep(0.05)
        self.get_logger().info(f"Carriage reached position {self.elmo_pos[f'carriage{self.carriage_id}']}.")

        # Wait for lift to reach target (if a target was provided)
        while lift and not (abs(self.elmo_pos[f'lift{self.carriage_id}'] - lift) <= 0.01):
            time.sleep(0.05)
        self.get_logger().info(f"Lift reached position {self.elmo_pos[f'lift{self.carriage_id}']}.")

        # If an event was passed in, signal completion
        if ev is not None:
            ev.set()
            self.get_logger().info("Set elmo event")


    def execute_elmo(self, lift: float, carriage: float, reached_event: threading.Event = None):
        self.get_logger().info(f"Executing ELMO move: lift={lift}, carriage={carriage}")
        if abs(self.elmo_pos[f'carriage{self.carriage_id}'] - carriage) <= 0.02:
            self.get_logger().info('Carriage already at position, no need to move.')
            carriage = None
        if abs(self.elmo_pos[f'lift{self.carriage_id}'] - lift) <= 0.02:
            self.get_logger().info('Lift already at position, no need to move.')
            lift = None

        if carriage == None and lift==None:
            self.get_logger().info(f"{carriage == None}, {lift==None}")
            if reached_event:
                reached_event.set()
            self.get_logger().info("ELMOs done")
            return

        if carriage is not None:
            self.get_logger().info(f"Moving carriage{self.carriage_id} to {carriage}")
            msg = Float32()
            msg.data = carriage
            self.goto_elmos[f"carriage{self.carriage_id}"].publish(msg)

        if lift is not None:
            self.get_logger().info(f"Moving lift{self.carriage_id} to {lift}")
            msg = Float32()
            msg.data = lift
            self.goto_elmos[f"lift{self.carriage_id}"].publish(msg)

        if reached_event is not None:
            threading.Thread(
                target=self.wait_for_elmos,
                args=(lift, carriage, reached_event,),
                daemon=True
            ).start()
        else:
            self.wait_for_elmos(lift, carriage)


    def handle_joints(self, msg):
        self.robot_joints.header = msg.header
        self.robot_joints.name = msg.name
        self.robot_joints.position = msg.position
        # for i in range(len(msg.name)):
        #     # finger_joint, joint_1, joint_2, joint_3, joint_4, joint_5, joint_6
        #     self.robot_joints.name.append(msg.name[i])
        #     self.robot_joints.position.append(msg.position[i])
        # self.get_logger().info(f"position: {self.robot_joints.name}")
        # self.get_logger().info(f"position: {self.robot_joints.position}")

    def get_tcp_pose(self):
        pass

    def get_current_joints(self):
        while len(self.robot_joints.position) == 0:
            rclpy.spin_once(self, timeout_sec=0.05)
        joints = JointTrajectoryPoint()
        for idx, name in enumerate(self.robot_joints.name):
            if name in self.joint_names:
                joints.positions.append(
                    self.robot_joints.position[self.robot_joints.name.index(name)]
                )
        joints.velocities = [0.0] * len(joints.positions)
        joints.time_from_start = Duration(sec=0)
        return joints

    def get_current_gripper(self):
        while len(self.robot_joints.position) == 0:
            rclpy.spin_once(self, timeout_sec=0.05)
        self.get_logger().info(f'{self.robot_joints.position}')
        return self.robot_joints.position[6]
    
    def get_snapshot(self):
        while len(self.elmo_pos) < 2:
            rclpy.spin_once(self, timeout_sec=0.05)

        return Snapshot(joints=self.get_current_joints(),
                        point=Pose(),
                        gripper=self.get_current_gripper(),
                        carriage=self.elmo_pos[f"carriage{self.carriage_id}"],
                        lift=self.elmo_pos[f"lift{self.carriage_id}"])


    def ang_wp_duration(self, start: JointTrajectoryPoint, goal: JointTrajectoryPoint):
        """
        :return: Minimum time required for an angular movement
        """
        dist = api_angular_distance(start, goal)
        joint = dist.index(max(dist))

        return angular_drive_duration(
            start.positions[joint],
            goal.positions[joint],
            self.joint_limits[joint]["vel"],
            self.joint_limits[joint]["acc"],
        )

    # Helper
    def max_angular_distances(
        self, joint_angles_list: List[JointTrajectoryPoint], from_current=False
    ):
        """
        Computes angular distances for each joint for a list of JointAngles and returns the highest ABSOLUTE value for each movement.
        :param joint_angles_list: List of consecutive JointAngles.
        :param from_current: Determines distance to first JointAngles. If True, computes angular distance from current robot
        pose to first pose in list. If False, uses a default distance of 5° to the first pose, i.e. assumes the robot is
        already at first pose.
        :return: The maximum angle moved by any joint when approaching JointAngles consecutively.
        """
        distances = []
        last = None

        for i, j in enumerate(joint_angles_list):
            current = j

            if i == 0:
                if not from_current:
                    distances.append([0.08 for _ in current.positions])
                    last = current
                    continue
                else:
                    last = self.get_current_joints()

            # distances.append([subtract_angular(x, y) for x, y in zip([x.value for x in current.joint_angles], [x.value for x in last.joint_angles])])
            # distances.append(np.abs(np.subtract([x.value for x in last.joint_angles], [x.value for x in current.joint_angles])))
            distances.append([abs(x) for x in api_angular_distance(last, current)])
            last = current
        # return max([max(x) for x in distances])
        return [max(x) for x in distances]

    def create_angular_waypoint(self, angles: JointTrajectoryPoint, duration):
        angles.velocities = [0.0] * len(angles.positions)
        angles.time_from_start = duration
        return angles

    def accumulate_trajectory_timing(self, traj: JointTrajectory):
        cumulative_time = 0.0
        for pt in traj.points:
            delta = pt.time_from_start.sec + pt.time_from_start.nanosec * 1e-9
            cumulative_time += delta
            pt.time_from_start = to_duration(cumulative_time)
        return traj

    def create_joint_traj(self, joints_list):
        traj = JointTrajectory()
        traj.joint_names = self.joint_names
        if len(joints_list) < 1:
            return traj

        last = self.get_current_joints()
        while all_close(joints_list[0], last, tolerance=0.01):
            self.get_logger().info(
                "First point of trajectory is too close to current pose, removing."
            )
            joints_list.pop(0)

        for i, j in enumerate(joints_list):
            traj.points.append(
                self.create_angular_waypoint(j, self.ang_wp_duration(last, j))
            )
            last = j

        traj = self.accumulate_trajectory_timing(traj)
        return traj

    # def execute_action(self, traj):
    #     self.publisher_.publish(traj)
    #     last = self.get_current_joints()
    #     goal = traj.points[-1]
    #     while not all_close(goal, last, tolerance=0.003):ex
    #         time.sleep(0.1)

       # ---------------------------
    # Gripper action
    # ---------------------------
    def execute_gripper(self, position: float, done_evt: Optional[threading.Event], max_effort: float = 100.0):
        # Store event to set it in the result callback.
        self._gripper_done_evt = done_evt
        self.get_logger().info(f"Executing gripper to position {position}...")
        self.send_gripper_command(position, max_effort)

    def send_gripper_command(self, position: float, max_effort: float = 100.0):
        """robotiq_2f_140: 0.75 for close, 0.0 for open"""
        self.gripper_success = None
        goal_msg = GripperCommand.Goal()
        goal_msg.command.position = position
        goal_msg.command.max_effort = max_effort

        while self.gripper_status != ROSRobotStatus.Idle.value:
            time.sleep(0.05)

        self.gripper_status = ROSRobotStatus.Moving.value
        self.get_logger().info(
            f"Sending gripper goal: position={position}, max_effort={max_effort}"
        )
        if not self.gripper_client.wait_for_server(timeout_sec=2.0):
            self.get_logger().error("Gripper action server not available")
            self.gripper_status = ROSRobotStatus.Idle.value
            # Unblock waiter on failure
            if getattr(self, "_gripper_done_evt", None):
                self._gripper_done_evt.set()
            return

        self.gripper_send_goal_future = self.gripper_client.send_goal_async(goal_msg)
        self.gripper_send_goal_future.add_done_callback(self.gripper_goal_response_callback)

    def gripper_goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("Gripper goal rejected")
            self.gripper_status = ROSRobotStatus.Idle.value
            if getattr(self, "_gripper_done_evt", None):
                self._gripper_done_evt.set()
            return

        self.get_logger().info("Gripper goal accepted")
        self.gripper_get_result_future = goal_handle.get_result_async()
        self.gripper_get_result_future.add_done_callback(self.gripper_result_callback)

    def gripper_result_callback(self, future):
        result = future.result().result
        self.get_logger().info(
            f"Gripper result: position={result.position:.3f}, effort={result.effort:.3f}, "
            f"reached={result.reached_goal}, stalled={result.stalled}"
        )
        self.gripper_success = (result.reached_goal and not result.stalled)
        self.milestones_gripper.put(("GRIPPER_MOVE_END" if self.gripper_success else "GRIPPER_MOVE_ABORT", None))
        self.gripper_status = ROSRobotStatus.Idle.value
        # Signal event to outside coordinator
        if getattr(self, "_gripper_done_evt", None):
            self._gripper_done_evt.set()


# ---------------------------
    # Robot trajectory action
    # ---------------------------
    def execute_action(self, traj: JointTrajectory,  done_evt: Optional[threading.Event]):
        # Start robot trajectory once; feedback will drive step sync.
        self._arm_done_evt = done_evt
        self.arm_success = None
        self._traj = traj  # keep for time->step mapping

        if not self.arm_action_client.wait_for_server(timeout_sec=2.0):
            self.get_logger().error("Arm action server not available")
            self.robot_status = ROSRobotStatus.Idle.value
            if getattr(self, "_arm_done_evt", None):
                self._arm_done_evt.set()
            return

        goal_msg = FollowJointTrajectory.Goal()
        goal_msg.trajectory = traj

        # Wait idle before new goal
        while self.robot_status != ROSRobotStatus.Idle.value:
            time.sleep(0.05)

        # Reset step progress
        with self._step_cv:
            self._current_step = -1

        self.robot_status = ROSRobotStatus.Moving.value
        self.get_logger().info("Sending trajectory goal...")
        self.arm_send_goal_future = self.arm_action_client.send_goal_async(
            goal_msg, feedback_callback=self.arm_feedback_callback
        )
        self.arm_send_goal_future.add_done_callback(self.arm_goal_response_callback)
    
    def arm_feedback_callback(self, feedback_msg):
        feedback = feedback_msg.feedback
        # self.get_logger().info(f"Feedback received: {feedback}")

    def arm_goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("Robot goal rejected")
            self.robot_status = ROSRobotStatus.Idle.value
            if getattr(self, "_arm_done_evt", None):
                self._arm_done_evt.set()
            return

        self.get_logger().info("Robot goal accepted")
        self.arm_get_result_future = goal_handle.get_result_async()
        self.arm_get_result_future.add_done_callback(self.arm_result_callback)

    def arm_result_callback(self, future):
        result = future.result().result
        self.get_logger().info(f"Robot result: error_code = {result.error_code}")
        self.arm_success = (result.error_code == 0)
        self.robot_status = ROSRobotStatus.Idle.value
        if getattr(self, "_arm_done_evt", None):
                self._arm_done_evt.set()

    # ---------------------------
    # Fault service (optional)
    # ---------------------------
    def clear_fault(self):
        req = Trigger.Request()
        self.fault_send_req_future = self.fault_client.call_async(req)
        self.fault_send_req_future.add_done_callback(self.fault_response_callback)

    def fault_response_callback(self, future):
        res = future.result()
        if res.success:
            self.get_logger().info("Fault reset successfully.")
        else:
            self.get_logger().warn(f"Failed to reset fault: {res.message}")

    # ---------------------------
    # milestone sync loop 
    # ---------------------------
    def sync_with_events(self, robot_event: threading.Event, *sync_events):
        # Consume milestones and set robot_event on MOVE_END
        self.milestones = Queue()  # reset queue
        self.follow_events = True

        while rclpy.ok() and self.follow_events:
            try:
                tag, payload = self.milestones.get(timeout=10.0)
                if tag == "MOVE_END":
                    self.get_logger().info("Finished Move")
                    robot_event.set()
                    # optionally block here until others done, if desired
                    self.follow_events = False
            except Empty:
                self.get_logger().warn("Did not get any action events.")
                continue




def main(args=None):
    rclpy.init(args=args)
    rc = RoutineConnect()
    try:
        rclpy.spin(rc)
    except KeyboardInterrupt:
        pass
    finally:
        rc.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
