#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# NOTE: Comments are in English as requested.

import json
import time
import threading
import ast

import rclpy
from rclpy.node import Node
from rclpy.executors import (
    MultiThreadedExecutor,
)  # could also use SingleThreadedExecutor
from rclpy.action import ActionClient
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.task import Future

from builtin_interfaces.msg import Duration
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
from std_msgs.msg import String

from ros2_custom_messages.srv import RoutineMgmt
from control_msgs.action import GripperCommand
from control_msgs.action import FollowJointTrajectory
from ros2_kitchen_control.service_nodes import *
from ros2_kitchen_control.routine_helper import *
from ros2_kitchen_control.routine_connect import RoutineConnect


class RoutinePlayer(Node):
    def __init__(self):
        super().__init__("routine_player")

        # Use reentrant group to allow overlapping callbacks if needed
        self.cb = ReentrantCallbackGroup()

        # RoutineConnect will use this Node's callbacks; it does NOT spin itself.
        self.rc = RoutineConnect()

        self.scenario = []
        self.robot_paused = False

        # Publisher for play response
        self.response_received = self.create_publisher(
            String, "routine/play/response", 10
        )

        # Subscribe routine id
        self.create_subscription(
            String,
            "routine/play/id",
            self.handle_routine_request,
            10,
            callback_group=self.cb,
        )


        # Service client to fetch routine by id
        self.get_by_id = get_json_service(self, "/routines/database/by_id")
        self.future: Future | None = None
        
        # Keep a reference to the executor (set later in main)
        self.executor: MultiThreadedExecutor | None = None  # <<< set in main

        logsuccess("RoutinePlayer node Startup finished.")

    # -------------------------
    # Helpers to publish result
    # -------------------------
    def pub_success(self, success: bool):
        msg = String()
        msg.data = json.dumps({"success": success})
        self.response_received.publish(msg)

    # -------------------------
    # Incoming routine requests
    # -------------------------
    def handle_routine_request(self, msg: String):
        # This callback is triggered by executor.spin_once() in the main loop.
        if not msg.data:
            self.pub_success(False)
            return
        
        try:
            msg_json = json.loads(msg.data)
            req_id = msg_json.get("id", "")
            req_step = msg_json.get("step", None)
        except json.JSONDecodeError:
            self.get_logger().error('Not a valid JSON')
            self.pub_success(False)
            return
        
        if not req_id:
            self.get_logger().error('No "id" field in request')
            self.pub_success(False)
            return

         # Prepare and send service request to get routine by ID        
        req = RoutineMgmt.Request()
        if req_step is not None:
            req.request = json.dumps({"id": req_id, "step": req_step})
        else:
            req.request = json.dumps({"id": req_id})
        self.get_logger().info(f"Send request to database {req.request}")
        self.future = self.get_by_id.call_async(req)

        # Option A: add callback, but then you must keep pumping executor to deliver it.
        self.future.add_done_callback(self.response_callback)

        # Option B: synchronously wait for this future (local spin) — uncomment if preferred:
        # rclpy.spin_until_future_complete(self, self.future, timeout_sec=5.0)  # <<< local spin
        # if self.future.done():
        #     self.response_callback(self.future)

    def response_callback(self, future: Future):
        try:
            response = future.result()
            load = json.loads(response.response)
            self.get_logger().info(f"Loaded routine data: {load}")
            self.scenario = SimpleScenario(**load["result"])
            self.get_logger().info(f"Loaded scenario: {self.scenario}")
            self.scenario = self.scenario.get_snap_list()
            self.get_logger().info(f"Loaded scenario snapshots: {self.scenario}")
            self.get_logger().info("Loaded scenario. Executing routine...")
            # self.get_logger().info(f'{self.scenario}')
            self.execute_routine()
        except Exception as e:
            self.get_logger().error(f"Service call failed: {e}")
            self.pub_success(False)

    def _wait_all(self, events, timeout):
        """Wait for all events until deadline; returns True if all set."""
        deadline = time.time() + timeout if timeout else None
        for ev in events:
            remaining = None if deadline is None else max(0.0, deadline - time.time())
            if not ev.wait(remaining):
                return False
        return True

    # -------------------------
    # Core routine executor
    # -------------------------
    def execute_routine(self):
        if not self.scenario:
            self.get_logger().warn("No routine loaded. Nothing to execute")
            self.pub_success(False)
            return False

        joints = [s.joints for s in self.scenario]
        # joints = deg2rad(joints)
        joints = repair_wlp(joints)

        jointWaypoints = []
        liftWaypoints = []
        carriageWaypoints = []
        gripperWaypoints = []
        # self.get_logger().warn("here")
        last = self.rc.get_current_joints()
        # self.get_logger().warn("here1")
        last_gripper = self.rc.get_current_gripper()
        # self.get_logger().warn("here2")
        last_lift = self.rc.get_current_lift()
        last_carriage = self.rc.get_current_carriage()

        for i, step in enumerate(self.scenario):
            self.get_logger().info(f"joints step {i}: {joints[i]}")
            close = all_close(last, joints[i], tolerance=0.1)
            # log close
            self.get_logger().info(f"joints close to last: {close}")
            gripper_all_close = gripper_close(
                last_gripper, step.gripper, tolerance=0.01
            )
            lift_close = elmo_close(last_lift, step.lift, tolerance=0.01)
            carriage_close = elmo_close(last_carriage, step.carriage, tolerance=0.01)
            # log elmo close
            self.get_logger().info(f"lift close to last: {lift_close}")
            self.get_logger().info(f"carriage close to last: {carriage_close}")
            # log gripper close
            self.get_logger().info(f"gripper close to last: {gripper_all_close}")
            # if i == 0 or close or not gripper_all_close: #when starting, or joints changed, or gripper changed
            if i == 0 or not gripper_all_close or not lift_close or not carriage_close: # when starting, or gripper changed
                jointWaypoints.append([])
                liftWaypoints.append([])
                carriageWaypoints.append([])
                gripperWaypoints.append([])
            
            if not gripper_all_close:
                gripperWaypoints[-1].append(step.gripper)
                # jointWaypoints.append([])
                # liftWaypoints.append([])
                # carriageWaypoints.append([])
                # gripperWaypoints.append([])

            if not close: # joints changed
                if i==0:
                    jointWaypoints[-1].append(last)
                jointWaypoints[-1].append(joints[i])
            
            # if not lift_close:
            liftWaypoints[-1].append(step.lift)
            
            # if not carriage_close:
            carriageWaypoints[-1].append(step.carriage)
            # gripperWaypoints[-1].append(step.gripper)

            last = joints[i]
            last_gripper = step.gripper

            last_lift = step.lift
            last_carriage = step.carriage
        
        self.get_logger().info(f"number of segments: {len(jointWaypoints)}")

        # --- Execute each robot segment and synchronize gripper by step ---
        for k, jointlist in enumerate(jointWaypoints):
            r_evt = threading.Event()
            g_evt = threading.Event()
            # log jointlist
            # self.get_logger().info(f"segment {k}: jointlist: {jointlist}")
            if len(jointlist) == 0:
                self.get_logger().info(f"segment {k}: empty jointlist, skipping")
                r_evt.set()
            else:
                traj = self.rc.create_joint_traj(jointlist)
                self.get_logger().info(f"segment {k}: traj points: {traj}")

                # 1) send robot trajectory (non-blocking; feedback/result handled via callbacks)
                self.rc.execute_action(traj, r_evt)
            
            if len(gripperWaypoints[k]) == 0:
                self.get_logger().info(f"segment {k}: empty gripper list, skipping")
                g_evt.set()
            else:
                # 2) for this segment, trigger gripper at each step
                self.rc.execute_gripper(gripperWaypoints[k][0], g_evt)

            # 3) elmo lift+carriage (possibly multiple sub-steps in this segment)
            elmo_evts = []
            # Use zip to pair lift & carriage waypoints
            for lift, carr in zip(liftWaypoints[k], carriageWaypoints[k]):
                self.get_logger().info(f"{k}seg: lift: {lift}, carriage:{carr}")
                ev = threading.Event()
                self.rc.execute_elmo(float(lift), float(carr), ev)
                elmo_evts.append(ev)

            robot_ok = r_evt.wait(30)
            gripper_ok = g_evt.wait(30)
            elmo_ok = self._wait_all(elmo_evts, 60.0)

            if not (robot_ok and gripper_ok and elmo_ok):
                self.get_logger().warn(
                    f"segment {k} sync wait timeout: robot_ok={robot_ok}, gripper_ok={gripper_ok}, elmo_ok={elmo_ok}"
                )
                # optional: handle recovery / abort here
            else:
                self.get_logger().info(f"segment {k} done (robot+gripper+elmo)")

            # # # 2) for each step i in this segment:
            # N = len(gripperWaypoints[k])
            # for i in range(N):

            #     # Trigger gripper at step i
            #     g_evt = threading.Event()
            #     self.rc.execute_gripper(gripperWaypoints[k][i], g_evt)

            # # 3) ensure robot reached last waypoint of this segment
            # last_idx = max(0, len(traj.points) - 1)
            # if not self._wait_robot_step(last_idx, timeout=60.0):  # <<< local pump
            #     self.get_logger().error("Robot trajectory finalization timeout")
            #     self.pub_success(False)
            #     return False

        self.get_logger().info("Routine execution finished.")
        self.pub_success(True)
        return True


def main(args=None):
    rclpy.init(args=args)
    rp = RoutinePlayer()
    executor = MultiThreadedExecutor()
    executor.add_node(rp)  # main node
    executor.add_node(rp.rc)  # secondary node inside RoutineConnect

    try:
        # Main loop with no background spin; just pump occasionally so subscriptions/services work.
        while rclpy.ok():
            executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        rp.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
