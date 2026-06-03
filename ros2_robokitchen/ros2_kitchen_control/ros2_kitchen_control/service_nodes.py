from ros2_custom_messages.srv import RoutineMgmt

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient

from control_msgs.action import GripperCommand
from control_msgs.action import FollowJointTrajectory

def get_json_service(node: Node, name: str):
    node.get_logger().info(f"Connecting to service {name}")
    client = node.create_client(RoutineMgmt, name)
    while not client.wait_for_service(timeout_sec=1.0):
        node.get_logger().info(f'Service {name} not available, waiting...')
    node.get_logger().info(f"Connected to service {name}")
    return client

def get_robot_service(node: Node):
    node.get_logger().info(f"Connecting to robot action server")
    client = ActionClient(node,
                FollowJointTrajectory,
                "/joint_trajectory_controller/follow_joint_trajectory",
            )
    while not client.wait_for_server(timeout_sec=1.0):
        node.get_logger().info(f'Service robot not available, waiting...')
    node.get_logger().info(f"Connected to service robot")
    return client

def get_gripper_service(node: Node):
    node.get_logger().info(f"Connecting to gripper action server")
    client = ActionClient(node,
                GripperCommand,
                "/robotiq_gripper_controller/gripper_cmd",
            )
    while not client.wait_for_server(timeout_sec=1.0):
        node.get_logger().info(f'Service gripper not available, waiting...')
    node.get_logger().info(f"Connected to service gripper")
    return client



