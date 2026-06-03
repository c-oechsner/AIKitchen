import getpass
from dataclasses import asdict
from datetime import datetime
from typing import List

import jsonpickle
import pymongo
from pymongo import errors

from bson import ObjectId

import rclpy
from rclpy.node import Node

from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from geometry_msgs.msg import Pose

from ros2_kitchen_control.routine_helper import Subroutine, list_converter, SimpleScenario

class ScenarioDBEntry:
    def __init__(self, scenario: List[Subroutine] = None, id="", name="", description="", creator="", **kwargs):
        self.id = id
        if '_id' in kwargs:
            self.id = str(kwargs['_id'])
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

    @classmethod
    def from_simple(cls, simple_entry: 'SimpleScenario'):
        sr = Subroutine(
            joints=[list_converter(JointTrajectoryPoint(), j) for j in simple_entry.joints],
            points=[list_converter(Pose(), p) for p in simple_entry.points],
            gripper=simple_entry.gripper,
            carriage=simple_entry.carriage,
            lift=simple_entry.lift
        )
        return cls(
            creator=simple_entry.creator,
            description=simple_entry.description,
            name=simple_entry.name,
            id=simple_entry.id,
            scenario=[sr]
        )

    @classmethod
    def from_json(cls, json_in):
        json_in['scenario'] = jsonpickle.decode(json_in['scenario'], classes=[Subroutine])
        return cls(**json_in)

    def to_simple(self):
        scenario: List[Subroutine] = jsonpickle.decode(self.scenario)
        return SimpleScenario(
            id=self.id,
            name=self.name,
            description=self.description,
            creator=self.creator,
            joints=[list_converter(j) for j in scenario[0].joints],
            points=[list_converter(p) for p in scenario[0].points],
            gripper=scenario[0].gripper,
            lift=scenario[0].lift,
            carriage=scenario[0].carriage
        )


class RoutineDB(Node):
    def __init__(self):
        super().__init__('routine_db_node')
        self.declare_parameter('db_ip', '10.163.18.109')
        self.declare_parameter('db_port', 27017)
        self.declare_parameter('routines_db_uri', 'mongodb://%s:%s' % (self.get_parameter('db_ip').value, self.get_parameter('db_port').value))
        self.declare_parameter('routines_db_name', 'KitchenRoutines')
        self.declare_parameter('routine_coll_name', 'kitchen_routines')
        self.declare_parameter('snaps_coll_name', 'kitchen_routines') ## todo add snaps coll

        uri = self.get_parameter('routines_db_uri').value
        db_name = self.get_parameter('routines_db_name').value
        routine_coll = self.get_parameter('routine_coll_name').value
        snaps_coll = self.get_parameter('snaps_coll_name').value

        self.client, self.db, self.routine_coll, self.snaps_coll = None, None, None, None

        self.connected = self.connect_db()

        if self.connected:
            self.get_logger().info(f"Routine database node startup complete.")
        else:
            self.get_logger().error(f"Routine database node startup failed.")
            raise KeyboardInterrupt
    
    def connect_db(self):
        # connect to server
        self.client = pymongo.MongoClient(self.get_parameter('routines_db_uri').value, serverSelectionTimeoutMS=5000)
        try:
            info = self.client.server_info()
        except errors.ServerSelectionTimeoutError as err:
            self.get_logger().error(f"Could not connect to MongoDB: {err}")
            return False
        self.get_logger().info(f"MongoDB server at {self.get_parameter('routines_db_uri').value} connected.")

        # check if database exists
        if self.get_parameter('routines_db_name').value in self.client.list_database_names():
            self.db = self.client[self.get_parameter('routines_db_name').value]
            self.get_logger().info(f"Database {self.get_parameter('routines_db_name').value} found.")
        else:
            self.get_logger().warn(f"Database {self.get_parameter('routines_db_name').value} not found. It will be created on first write.")
        
        self.db = self.client[self.get_parameter('routines_db_name').value]

        # check if collections exist
        if self.get_parameter('routine_coll_name').value in self.db.list_collection_names():
            self.routine_coll = self.db[self.get_parameter('routine_coll_name').value]
            self.get_logger().info(f"Collection {self.get_parameter('routine_coll_name').value} found.")
        else:
            self.get_logger().warn(f"Collection {self.get_parameter('routine_coll_name').value} not found. It will be created on first write.")

        if self.get_parameter('snaps_coll_name').value in self.db.list_collection_names():
            self.snaps_coll = self.db[self.get_parameter('snaps_coll_name').value]
            self.get_logger().info(f"Collection {self.get_parameter('snaps_coll_name').value} found.")
        else:         
            self.get_logger().warn(f"Collection {self.get_parameter('snaps_coll_name').value} not found. It will be created on first write.")
        
        return True
        

    def save_simple_scenario(self, sc: SimpleScenario, as_snap=False):
        if sc.id:
            succ = self.routine_coll.replace_one({'_id': ObjectId(sc.id)}, asdict(sc))
        else:
            if as_snap:
                succ = self.snaps_coll.insert_one(asdict(sc))
            else:
                succ = self.routine_coll.insert_one(asdict(sc))
            if succ.acknowledged:
                sc.id = str(succ.inserted_id)

        if succ.acknowledged:
            self.get_logger().info(f"Saved scenario {sc.name} by {sc.creator} to DB: ID {sc.id}")
            return sc

        self.get_logger().error(f"Failed to save scenario {sc.name} by {sc.creator} to DB")
        return None

    def get_simple_scenario(self, id: str, is_snap=False):
        collection = self.snaps_coll if is_snap else self.routine_coll
        res = collection.find_one(ObjectId(id))
        if not res:
            self.get_logger().error(f"Could not find scenario ID {id}")
            return None
        ssc = SimpleScenario.from_db(res)
        self.get_logger().info(f"Found scenario {ssc.name} by {ssc.creator} with ID {id}")
        return ssc

    def save_scenario(self, db_entry: ScenarioDBEntry = None, scenario=None, name="", creator="", description=""):
        if scenario:
            scenario = ScenarioDBEntry(scenario=scenario, name=name, creator=creator, description=description)
        elif db_entry:
            scenario = db_entry

        if scenario.id:
            succ = self.routine_coll.update_one({'_id': ObjectId(scenario.id)}, {"$set": scenario.__dict__})
            self.get_logger().info(f"Updated scenario ID {scenario.id}")
        else:
            succ = self.routine_coll.insert_one(scenario.__dict__)
            self.get_logger().info(f"Inserted new scenario with ID {succ.inserted_id}")
            if succ.acknowledged:
                scenario.id = str(succ.inserted_id)

        if not succ.acknowledged:
            self.get_logger().error(f"Failed to save scenario {scenario.name}")
            return None
        return scenario

    def get_from_db(self, scenario_id: str):
        res = self.routine_coll.find_one(ObjectId(scenario_id))
        if not res:
            self.get_logger().error(f"Could not find scenario ID {scenario_id}")
            return None
        self.get_logger().info(f"Found scenario {res['name']} by {res['creator']}")
        return ScenarioDBEntry.from_json(res)

    def load_scenario(self, scenario_id: str, simple=False):
        res = self.get_from_db(scenario_id)
        if not res:
            return None
        return res.to_simple() if simple else res.scenario

    def list_scenarios(self, snaps=False):
        coll = self.snaps_coll if snaps else self.routine_coll
        res = coll.find()
        ret = {}
        for s in res:
            sid = str(s["_id"])
            ret[sid] = {
                "name": s.get("name", ""),
                "create_date": s["_id"].generation_time,
                "creator": s.get("creator", ""),
                "description": s.get("description", "")
            }
        return ret

    def delete_scenario(self, sid: str = "", is_snap=False):
        coll = self.snaps_coll if is_snap else self.routine_coll
        res = coll.delete_one({"_id": ObjectId(sid)})
        return res.acknowledged

    def _delete_all(self, is_snap=False):
        coll = self.snaps_coll if is_snap else self.routine_coll
        res = coll.delete_many({})
        return res.acknowledged

def main(args=None):
    rclpy.init(args=args)
    rd = RoutineDB()
    try:
        rclpy.spin(rd)
    except KeyboardInterrupt:
        pass
    finally:
        rd.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()

# def main(args=None):
#     rclpy.init(args=args)
#     node = RoutineDB()
#     print("RoutineDB Node ready. Use this in your ROS 2 launch or test scripts.")
#     rclpy.spin_once(node, timeout_sec=0)  # only init + exit
#     node.destroy_node()
#     rclpy.shutdown()
