#!/usr/bin/env python3
import json
from dataclasses import asdict
from json import JSONDecodeError

import rclpy
from rclpy.node import Node

from ros2_kitchen_control.routine_mongo_connect import RoutineDB
from ros2_kitchen_control.routine_helper import *
from ros2_kitchen_control.service_nodes import * 
from ros2_custom_messages.srv import RoutineMgmt


class ROSMongoConnect(Node):
    def __init__(self):
        super().__init__("routine_database")

        self.db = RoutineDB()

        # Create services
        self.create_service(RoutineMgmt, '/routines/database/by_id', self.handle_routine_query)
        self.create_service(RoutineMgmt, '/routines/database/list', self.handle_list_query)
        self.create_service(RoutineMgmt, '/routines/database/save', self.handle_save_query)
        self.create_service(RoutineMgmt, '/routines/database/delete', self.handle_delete_query)
        self.create_service(RoutineMgmt, '/routines/database/snap', self.handle_snap_query)

        logsuccess("Routine Database Node startup finished.")

    def handle_snap_query(self, request: RoutineMgmt.Request, response: RoutineMgmt.Response):
        try:
            query = json.loads(request.request)
            if not any(k in query for k in ['id', 'delete', 'list', 'scenario']):
                raise KeyError
        except KeyError:
            response.response = json.dumps({
                'success': False,
                'result': 'Snap Request needs JSON with fields id:str, delete:bool, list:bool, scenario:str'
            })
            return response
        else:
            if query.get('list', False):
                return self.handle_list_query(request, response, is_snap=True)
            elif query.get('id') and not query.get('delete', False):
                return self.handle_routine_query(request, response, is_snap=True)
            elif query.get('id') and query.get('delete', False):
                return self.handle_delete_query(request, response, is_snap=True)
            elif query.get('scenario'):
                new_request = RoutineMgmt.Request()
                new_request.request = json.dumps(query['scenario'])
                return self.handle_save_query(new_request, response, is_snap=True)

    def handle_delete_query(self, request: RoutineMgmt.Request, response: RoutineMgmt.Response, is_snap=False):
        try:
            query = json.loads(request.request)
            query_id = query['id']
        except Exception:
            response.response = json.dumps({
                "success": False,
                "result": "Request needs JSON with field 'id'."
            })
            return response

        res = self.db.delete_scenario(query_id, is_snap)
        if res:
            response.response = json.dumps({
                "success": True,
                "result": f"Deleted Routine ID {query_id}."
            })
        else:
            response.response = json.dumps({
                "success": False,
                "result": f"Could not delete Routine ID {query_id}."
            })
        return response

    def handle_routine_query(self, req: RoutineMgmt.Request, resp: RoutineMgmt.Response, is_snap=False):
        try:
            query = json.loads(req.request)
            query_id = query.get('id', '')
            if not query_id:
                raise KeyError
            step_index = query.get("step", None)
            
        except Exception:
            resp.response = json.dumps({
                "success": False,
                "result": "Request must contain valid 'id'."
            })
            return resp

        res = self.db.get_simple_scenario(query_id, is_snap)
        # self.get_logger().info(str(res))
        if res is None:
            resp.response = json.dumps({
                "success": False,
                "result": f"Could not find Routine ID {query_id}"
            })
        else:
            if step_index is not None:
                res = res.from_index(step_index)
            resp.response = json.dumps({
                "success": True,
                "result": asdict(res)
            })
        self.get_logger().info(str(resp))
        
                
        
        return resp

    def handle_list_query(self, request: RoutineMgmt.Request, response: RoutineMgmt.Response, is_snap=False):
        ret = self.db.list_scenarios(snaps=is_snap)
        response.response = json.dumps(ret, default=str)
        return response

    def handle_save_query(self, request: RoutineMgmt.Request, response: RoutineMgmt.Response, is_snap=False):
        try:
            req = json.loads(request.request)
        except JSONDecodeError:
            response.response = json.dumps({
                'success': False,
                'result': 'Could not decode request JSON.'
            })
            return response

        valid_keys = [f for f in dir(SimpleScenario()) if not f.startswith('__')]
        if not all(k in valid_keys for k in req.keys()):
            response.response = json.dumps({
                'success': False,
                'result': f"Invalid keys in request. Expected keys: {', '.join(valid_keys)}"
            })
            return response

        res = self.db.save_simple_scenario(SimpleScenario(**req), as_snap=is_snap)
        if res is not None:
            response.response = json.dumps({'success': True, 'id': res.id})
        else:
            self.get_logger().error("Could not save item to database.")
            response.response = json.dumps({'success': False})
        return response


def main(args=None):
    rclpy.init(args=args)
    node = ROSMongoConnect()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().warn("Shutdown from keyboard")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()

