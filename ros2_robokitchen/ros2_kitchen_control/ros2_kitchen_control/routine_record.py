#!/usr/bin/env python3
import json
from dataclasses import asdict
from json import JSONDecodeError

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from rclpy.client import Client
import time
from rclpy.executors import MultiThreadedExecutor

from ros2_custom_messages.srv import RoutineMgmt
from ros2_kitchen_control.routine_helper import *
from ros2_kitchen_control.routine_connect import RoutineConnect
from example_interfaces.srv import Trigger


class RoutineRecorder(Node):
    def __init__(self):
        super().__init__("routine_record")
        self.scenario: SimpleScenario = None
        from rclpy.callback_groups import ReentrantCallbackGroup

        self.cb = ReentrantCallbackGroup()
        self.rc = RoutineConnect()  # self , callback_group=self.cb)

        # Service servers
        self.create_service(
            RoutineMgmt, "routine/rec/add", self.add_snapshot, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt, "routine/rec/move", self.move_snapshot, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt, "routine/rec/save", self.save_routine, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt, "routine/rec/copy", self.copy_routine, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt, "routine/rec/fav", self.save_snap, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt, "routine/rec/load", self.load_existing, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt, "routine/rec/delete", self.handle_delete, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt, "routine/rec/new", self.new_scenario, callback_group=self.cb
        )
        self.create_service(
            RoutineMgmt,
            "routine/rec/movetostep",
            self.move_to_step,
            callback_group=self.cb,
        )
        self.create_service(
            RoutineMgmt,
            "routine/rec/gripper",
            self.ui_mv_gripper,
            callback_group=self.cb,
        )

        # Service clients
        self.fault_client = self.create_client(Trigger, "/fault_controller/reset_fault")

        def _log_fault_availability():
            # quick check without blocking node startup
            if not self.fault_client.wait_for_service(timeout_sec=0.0):
                self.get_logger().info(
                    "Waiting for /fault_controller/reset_fault; continuing without blocking."
                )
            else:
                self.get_logger().info("/fault_controller/reset_fault is available.")

        import threading

        threading.Thread(target=_log_fault_availability, daemon=True).start()

        self.save_current = self.create_client(
            RoutineMgmt, "/routines/database/save", callback_group=self.cb
        )
        self.load_scenario = self.create_client(
            RoutineMgmt, "/routines/database/by_id", callback_group=self.cb
        )
        self.snap_service = self.create_client(
            RoutineMgmt, "/routines/database/snap", callback_group=self.cb
        )
        self.play_direct = self.create_client(
            RoutineMgmt, "/routine/play/routine", callback_group=self.cb
        )
        self.goto_step = self.create_publisher(
            String, "/routine/play/id", 10
        )
        self.db_delete = self.create_client(
            RoutineMgmt, "/routines/database/delete", callback_group=self.cb
        )

        logsuccess("Routine Recorder Startup Finished")

    def call_service(self, client:Client, request_obj, timeout_sec: float = 3.0):
        # 1) quick, bounded availability check
        if not client.wait_for_service(timeout_sec=min(0.5, timeout_sec)):
            raise RuntimeError(
                f"Service {getattr(client, 'srv_name', '<unknown>')} unavailable"
            )

        # 2) issue call and let the executor pump callbacks in other threads
        fut = client.call_async(request_obj)
        end = time.monotonic() + timeout_sec
        while not fut.done() and time.monotonic() < end:
            time.sleep(0.01)

        if not fut.done():
            raise TimeoutError(f"Service {client.service_name} timed out after {timeout_sec:.1f}s for request {request_obj}")

        exc = fut.exception()
        if exc:
            raise exc
        return fut.result()

    def handle_delete(self, request, response):
        try:
            query = json.loads(request.request)
            id, is_snap = query["id"], query["is_snap"]
        except Exception:
            err = "Invalid JSON request"
            self.get_logger().error(err)
            response.response = json.dumps({"success": False, "result": err})
            return response

        srv_req = RoutineMgmt.Request()
        srv_req.request = request.request
        try:
            res: RoutineMgmt.Response = self.call_service(
                self.db_delete, srv_req
            )  # pyright: ignore[reportAssignmentType]
            data = json.loads(res.response)
            if not data.get("success"):
                raise RuntimeError(data.get("result") or data)
            #self.scenario = SimpleScenario.from_db(**data["result"])
            self.get_logger().info(f"Deleted scenario ID {id}: {data.get('result')}")
            response.response = json.dumps({"success": True, "result": data})
            return response
        except RuntimeError as e:
            self.get_logger().error(f"/routine/rec/delete failed: {e} with db result {data}")
            response.response = json.dumps({"success": False, "error": str(e)})
            return response
        

        if not is_snap:
            self.scenario = None
        response.response = res.response
        return response

    def ui_mv_gripper(self, request, response):
        try:
            direction = json.loads(request.request)["direction"]
        except:
            response.response = 'Gripper request must be JSON with field "direction"'
            return response

        move_val = 0.1 if direction > 0 else -0.1
        new_gripper = max(0.0, min(1.0, self.rc.get_current_gripper() + move_val))
        self.rc.send_gripper_command(new_gripper)
        response.response = json.dumps({"success": True})
        return response

    def copy_routine(self, request, response):
        self.scenario.id = ""
        return self.save_routine(request, response)

    def save_snap(self, request, response):
        try:
            query = json.loads(request.request)
            index = query["index"]
            if not -1 < index < len(self.scenario):
                raise ValueError
        except:
            err = (
                f'Invalid JSON with field "index" in range [0,{len(self.scenario) - 1}]'
            )
            self.get_logger().error(err)
            response.response = json.dumps({"success": False, "result": err})
            return response

        sc = self.scenario.from_index(index)
        sc.name = query["name"]
        sc.description = query["description"]
        sc.creator = self.scenario.creator

        snap_req = RoutineMgmt.Request()
        snap_req.request = json.dumps(
            {"id": None, "delete": None, "list": None, "scenario": asdict(sc)}
        )
        try:
            res: RoutineMgmt.Response = self.call_service(
                self.snap_service, snap_req
            )  # pyright: ignore[reportAssignmentType]
            data = json.loads(res.response)
            if not data.get("success"):
                raise RuntimeError(data.get("result") or data)
            self.scenario = SimpleScenario(**data["result"])
            response.response = json.dumps({"success": True, "result": data})
            return response
        except Exception as e:
            response.response = json.dumps({"success": False, "error": str(e)})
            return response
        response.response = res.response
        return response

    def move_to_step(self, request, response):
        try:
            payload = json.loads(request.request or "{}")
            index = payload.get("index", None)

            if self.scenario is None:
                raise RuntimeError("No scenario loaded.")
            n = len(self.scenario)
            if not isinstance(index, int):
                raise ValueError(f"index must be int, got {type(index).__name__}")
            if not (0 <= index < n):
                raise IndexError(
                    f"index {index} out of range [0,{max(n-1,0)}] (len={n})"
                )

            play_req = RoutineMgmt.Request()
            #play_req.request = json.dumps(asdict(self.scenario.from_index(index)))
            play_req.request = json.dumps({"step": index, "id": self.scenario.id})
            try:
                self.get_logger().info(f"Publishing move to step {index} for scenario ID {self.scenario.id}")
                res: RoutineMgmt.Response = self.goto_step.publish(String(data=play_req.request))
                #data = json.loads(res.response)
                #if not data.get("success"):
                #    raise RuntimeError(data.get("result") or data)
                #self.scenario = SimpleScenario(**data["result"])
                #response.response = json.dumps({"success": True, "result": data})
                response.response = json.dumps({"success": True})
                return response
            except Exception as e:
                self.get_logger().error(f"/routine/rec/load failed: {e}")
                response.response = json.dumps({"success": False, "error": str(e)})
                return response

        except Exception as e:
            self.get_logger().error(f"move_to_step failed: {e}")
            response.response = json.dumps({"success": False, "error": str(e)})
            return response

    def move_snapshot(self, request, response):
        try:
            query = json.loads(request.request)
            index = query["index"]
            moveto = query.get("moveto")
            if not -1 < index < len(self.scenario):
                raise ValueError
        except:
            err = f"Invalid move request."
            self.get_logger().error(err)
            response.response = json.dumps({"success": False, "result": err})
            return response

        self.scenario.move_snap(index, moveto)
        return self.save_routine(request, response)

    def load_existing(self, request, response):
        try:
            req_id = json.loads(request.request)["id"]
        except:
            err = 'Not a valid JSON with field "id".'
            self.get_logger().error(err)
            response.response = json.dumps({"success": False, "result": err})
            return response

        load_req = RoutineMgmt.Request()
        load_req.request = json.dumps({"id": req_id})
        try:
            res = self.call_service(self.load_scenario, load_req)
            data = json.loads(res.response)
            if not data.get("success"):
                raise RuntimeError(data.get("result") or data)
            self.scenario = SimpleScenario(**data["result"])
            response.response = json.dumps({"success": True, "result": data})
            return response
        except Exception as e:
            response.response = json.dumps({"success": False, "error": str(e)})
            return response
        data = json.loads(res.response)
        self.scenario = SimpleScenario(**data["result"])
        self.get_logger().info(f"Successfully loaded scenario {req_id}")
        response.response = json.dumps({"success": True, "result": data})
        return response

    def add_snapshot(self, request, response):
        # if not self.rc.elmos_ready():
        #     err = "ELMO Devices not calibrated."
        #     self.get_logger().error(err)
        #     response.response = json.dumps({"success": False, "result": err})
        #     return response

        if self.scenario is None:
            self.new_scenario()
            self.get_logger().info("Created new scenario for adding snapshot.")

        index = len(self.scenario)
        snap_id = None

        if request.request:
            req = json.loads(request.request)
            index = req.get("index", index)
            snap_id = req.get("snap_id")
            self.get_logger().info(f"Adding snapshot: got target index {index}, got snap_id {snap_id}")

        if not snap_id:
            self.scenario.insert_snap(self.rc.get_snapshot(), index)
            self.get_logger().info("Added Snapshot from current robot state.")
        else:
            snap_req = RoutineMgmt.Request()
            snap_req.request = json.dumps(
                {"id": snap_id, "scenario": None, "delete": False, "list": False}
            )
            try:
                res = self.call_service(self.snap_service, snap_req)
                data = json.loads(res.response)
                if not data.get("success"):
                    raise RuntimeError(data.get("result") or data)
                self.scenario = SimpleScenario(**data["result"])
                response.response = json.dumps({"success": True, "result": data})
                return response
            except RuntimeError as e:
                response.response = json.dumps({"success": False, "error": str(e)})
                self.get_logger().error(f"/routine/rec/add: database operation failed {e} with db result {data}")
                return response
            except Exception as e:
                response.response = json.dumps({"success": False, "error": str(e)})
                self.get_logger().error(f"/routine/rec/add: Creating Scenario object failed {e}")
                return response
            db_snap = json.loads(res.response)
            self.scenario.insert_snap(
                SimpleScenario(**db_snap["result"]).get_snap_list()[0], index
            )

        self.get_logger().info("Added Snapshot. Saving to database.")
        return self.save_routine(RoutineMgmt.Request(), response)

    def new_scenario(self, request=None, response=None):
        self.cleanup()
        self.scenario = SimpleScenario()

        self.get_logger().info("Created new scenario.")
        if request and request.request:
            req = json.loads(request.request)
            self.get_logger().info(f"Creating new scenario with data: {req}")
            self.scenario.name = req.get("name", self.scenario.name)
            self.scenario.description = req.get(
                "description", self.scenario.description
            )
            self.scenario.creator = req.get("creator", self.scenario.creator)

        return self.save_routine(
            request or RoutineMgmt.Request(), response or RoutineMgmt.Response()
        )

    def cleanup(self):
        if self.scenario and self.scenario.id:
            if len(self.scenario) == 0:
                self.get_logger().warn("Current scenario is empty. Deleting.")
                delete_req = RoutineMgmt.Request()
                delete_req.request = json.dumps(
                    {"id": self.scenario.id, "is_snap": False}
                )
                try:
                    self.call_service(self.db_delete, delete_req)
                except Exception as e:
                    self.get_logger().error(f"Failed to delete scenario: {e}")
                    return
            else:
                self.get_logger().info("Saving non-empty scenario.")
                self.save_routine(RoutineMgmt.Request(), RoutineMgmt.Response())

            self.scenario = None

    def save_routine(self, request=None, response=None):
        request = request or RoutineMgmt.Request()
        response = response or RoutineMgmt.Response()

        meta = {"name": "", "description": "", "creator": ""}

        self.get_logger().info("Saving routine.")

        if self.scenario is None:
            self.scenario = SimpleScenario()

        if request.request and len(request.request) > 0:
            req_data = json.loads(request.request)
            for k in meta:
                if k in req_data:
                    self.get_logger().info(
                        f"Applying field {k}:{req_data[k]} from request."
                    )
                    self.scenario.__dict__[k] = req_data[k]

        self.get_logger().info(f"Routine has {len(self.scenario)} steps.")
        # srv_req = RoutineMgmt.Request()
        # srv_req.request = json.dumps(asdict(self.scenario))
        # self.get_logger().info(f"Request: {srv_req}")
        # try:
        #     res = self.call_service(self.save_current, srv_req)
        #     self.get_logger().info(f"res: {res}")
        #     data = json.loads(res.response)
        #     self.get_logger().info(f"data: {data}")
        #     if not data.get("success"):
        #         self.get_logger().error(f"Failed to save scenario: {data.get('result')}")
        #         raise RuntimeError(data.get("result") or data)
        #     self.scenario = SimpleScenario(**data["result"])
        #     self.get_logger().info(f"Current scenario ID: {self.scenario.id}")
        #     response.response = json.dumps({"success": True, "result": data})
        #     self.get_logger().info(f"Response: {response.response}")
        #     return response
        # except Exception as e:
        #     response.response = json.dumps({"success": False, "error": str(e)})
        #     return response
        srv_req = RoutineMgmt.Request()
        srv_req.request = json.dumps(asdict(self.scenario))
        query = self.call_service(self.save_current, srv_req)
        result = json.loads(query.response)
        self.scenario.id = result["id"]
        response.response = json.dumps({"success": True, "id": self.scenario.id})
        return response

    def rec_set_fingers_hor(self, request=None, response=None):
        self.get_logger().info("Moving fingers to horizontal position.")

        curr = self.rc.get_current_joints()
        curr.positions[6] = 0.0  # Set the finger joints to horizontal position

        traj = self.rc.create_joint_traj([curr])
        self.rc.execute_action(traj)

        return response

    def rec_set_wrist_hor(self, request=None, response=None):
        self.get_logger().info("Moving wrist to horizontal position.")
        # Implement the logic to set the wrist to horizontal position
        return response


def main(args=None):
    rclpy.init(args=args)
    node = RoutineRecorder()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    executor.add_node(node.rc)
    try:
        while rclpy.ok():
            executor.spin()
    except KeyboardInterrupt:
        node.get_logger().warning("Shutdown")
    finally:
        node.destroy_node()
        rclpy.shutdown()
