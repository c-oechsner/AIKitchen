import rclpy
from rclpy.node import Node
from builtin_interfaces.msg import Duration

from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
from rclpy.action import ActionClient
from control_msgs.action import GripperCommand
from std_msgs.msg import String

import json

class RoutinePlayer(Node):
    
    def __init__(self, node=False):
        if node:
            super().__init__('routine_player')

        # name of the controller to publish to
        self.declare_parameter("joint_controller_name", "joint_trajectory_controller") # for joints

        #Publisher
        joint_controller_name = self.get_parameter("joint_controller_name").value
        joint_publish_topic = "/" + joint_controller_name + "/" + "joint_trajectory"
        self.publisher_ = self.create_publisher(JointTrajectory, joint_publish_topic, 1)

        self.response_received = self.create_publisher(String, "routine/play/response", 10)

        #Subscriber
        self.joint_state_sub = self.create_subscription(JointState, "joint_states", self.joint_state_callback, 10)
        self.create_subscription(String, "routine/play/id", self.handle_routine_request, 10)

        
        #Feedbacks
        self.joint_state_fbk = JointState()

        #States
        self.joint_state_msg_received = False

    
    def joint_state_callback(self, msg):

        if not self.joint_state_msg_received:
            self.joint_state_fbk.header = msg.header
            for i in range(len(msg.name)):
                self.joint_state_fbk.name.append(msg.name[i])
                self.joint_state_fbk.position.append(msg.position[i])
                print(f"position: {self.joint_state_fbk.name}")
                print(f"position: {self.joint_state_fbk.position}")
            self.joint_state_msg_received = True
        else:
            return
    
    def pub_success(self, success:bool):
        msg = String()
        msg.data = json.dumps({"success": success})
        self.response_received.publish(msg)
    
    
