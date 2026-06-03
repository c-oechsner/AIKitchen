#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
import pymongo
import getpass
import jsonpickle
from bson.objectid import ObjectId
from datetime import datetime

#from kitchen_interfaces.srv import *
from ros2_custom_messages.srv import SaveScenario, LoadScenario, EditScenario, ListScenario, DeleteScenario

from routine_helper import Subroutine  

class ScenarioDBEntry:
    def __init__(self, scenario=None, name="", description="", creator=""):
        if scenario is None:
            scenario = []
        if creator == "":
            creator = getpass.getuser()
        if name == "":
            name = datetime.now().strftime('%Y%m%d-%H%M%S')
        self.scenario = jsonpickle.encode(scenario)
        self.name = name
        self.description = description
        self.creator = creator
        self.length = len(scenario)


class RoutineDB(Node):
    def __init__(self):
        super().__init__('routines_db_node')

        self.declare_parameter('routines_db_uri', 'mongodb://localhost:27017')
        self.declare_parameter('routines_db_name', 'KitchenRoutines')
        self.declare_parameter('routines_coll_name', 'kitchen_routines')

        db_uri = self.get_parameter('routines_db_uri').get_parameter_value().string_value
        db_name = self.get_parameter('routines_db_name').get_parameter_value().string_value
        coll_name = self.get_parameter('routines_coll_name').get_parameter_value().string_value

        self.client = pymongo.MongoClient(db_uri)
        self.db = self.client[db_name]
        self.coll = self.db[coll_name]

        self.create_service(SaveScenario, 'save_scenario', self.save_scenario)
        self.create_service(LoadScenario, 'load_scenario', self.load_scenario)
        self.create_service(EditScenario, 'edit_scenario', self.edit_scenario)
        self.create_service(ListScenario, 'list_scenarios', self.list_scenarios)
        self.create_service(DeleteScenario, 'delete_scenario', self.delete_scenario)

        self.get_logger().info('Routines DB Node is running...')

    def save_scenario(self, request, response):
        scenario = ScenarioDBEntry(scenario=request.scenario, name=request.name, creator=request.creator)
        succ = self.coll.insert_one(scenario.__dict__)
        if succ.acknowledged:
            self.get_logger().info(f"Saved scenario {scenario.name} by {scenario.creator} (ID: {succ.inserted_id})")
            response.success = True
            response.message = str(succ.inserted_id)
        else:
            self.get_logger().error(f"Failed to save scenario {scenario.name}")
            response.success = False
            response.message = "Database insert failed."
        return response

    def load_scenario(self, request, response):
        try:
            res = self.coll.find_one({"_id": ObjectId(request.scenario_id)})
            if res:
                scenario = jsonpickle.decode(res["scenario"], classes=[ScenarioDBEntry])
                self.get_logger().info(f"Loaded scenario {res['name']} by {res['creator']}")
                response.scenario = scenario.scenario
                response.name = res["name"]
                response.creator = res["creator"]
                response.description = res.get("description", "")
            else:
                self.get_logger().warn(f"Scenario ID {request.scenario_id} not found.")
        except Exception as e:
            self.get_logger().error(f"Error loading scenario: {e}")
        return response

    def edit_scenario(self, request, response):
        try:
            result = self.coll.update_one(
                {"_id": ObjectId(request.scenario_id)},
                {"$set": {"scenario": request.scenario}})
            if result.matched_count == 0:
                self.get_logger().info(f"No match for ID {request.scenario_id}")
            elif result.modified_count == 0:
                self.get_logger().info(f"No changes made for ID {request.scenario_id}")
            else:
                self.get_logger().info(f"Scenario {request.scenario_id} updated.")
        except Exception as e:
            self.get_logger().error(f"Error editing scenario: {e}")
        return response

    def list_scenarios(self, request, response):
        res = self.coll.find()
        scenario_list = []
        for s in res:
            scenario_list.append({
                "id": str(s["_id"]),
                "name": s["name"],
                "date": str(s["_id"].generation_time),
                "creator": s["creator"],
                "subroutine_count": s["length"]
            })
        response.scenarios = scenario_list
        return response

    def delete_scenario(self, request, response):
        try:
            if request.scenario_id == "all":
                result = self.coll.delete_many({})
                self.get_logger().info(f"Deleted {result.deleted_count} scenarios")
                response.success = True
            else:
                result = self.coll.delete_one({"_id": ObjectId(request.scenario_id)})
                if result.deleted_count > 0:
                    self.get_logger().info(f"Deleted scenario {request.scenario_id}")
                    response.success = True
                else:
                    self.get_logger().warn(f"Scenario ID {request.scenario_id} not found")
                    response.success = False
        except Exception as e:
            self.get_logger().error(f"Error deleting scenario: {e}")
            response.success = False
        return response


# def main(args=None):
#     rclpy.init(args=args)
#     db_node = RoutineDB()
#     rclpy.spin(db_node)
#     db_node.destroy_node()
#     rclpy.shutdown()
