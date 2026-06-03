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
from kitchen_helpers.tools import logsuccess
from routine_connect import RoutineConnect
from ros2_kitchen_control.test.routine_helper_old import *

class RobotTest(Node):
    def __init__(self):
        super().__init__('robot_test')
        self.rc = RoutineConnect()
        self.response_received = self.create_publisher(String, "robot_test/response", 10)
        self.scenario = []
        self.robot_paused = False

        # Create subscribers and services
        self.get_logger().info("Starting robot test subscriber")
        self.create_subscription(String, "robot_test/command", self.handle_command, 10)
        self.create_service(JSONMessages, "robot_test/execute", self.execute_direct)

        logsuccess("Robot Test Node Startup finished.")

    def execute_direct(self, request, response):
        """
        Execute robot movement directly
        """
        try:
            # Parse joint angles from request
            joints_data = json.loads(request.request)
            self.get_logger().info(f"Received joint angles: {joints_data}")
            
            # Create joint angle list
            joint_angles = []
            for i, angle in enumerate(joints_data['joints']):
                joint_angles.append(JointAngle(i, angle))
            
            # Create waypoints
            waypoints = []
            waypoints.append(JointAngles(joint_angles=joint_angles))
            
            # Execute robot movement
            wpl = self.rc.create_angular_waypoint_list(waypoints)
            if wpl:
                req = createWaypointlistRequest(wpl)
                self.rc.execute_action(req)
                response.response = json.dumps({'success': True})
            else:
                response.response = json.dumps({'success': False, 'error': 'Failed to create waypoint list'})
                
        except Exception as e:
            self.get_logger().error(f"Error executing robot movement: {str(e)}")
            response.response = json.dumps({'success': False, 'error': str(e)})
        
        return response

    def handle_command(self, msg):
        """
        Handle command messages
        """
        if len(msg.data) > 0:
            try:
                command = json.loads(msg.data)
                self.get_logger().info(f'Received command: {command}')
                
                if command.get('type') == 'move':
                    # Handle movement command
                    joints = command.get('joints', [])
                    if joints:
                        joint_angles = []
                        for i, angle in enumerate(joints):
                            joint_angles.append(JointAngle(i, angle))
                        
                        waypoints = []
                        waypoints.append(JointAngles(joint_angles=joint_angles))
                        
                        wpl = self.rc.create_angular_waypoint_list(waypoints)
                        if wpl:
                            req = createWaypointlistRequest(wpl)
                            self.rc.execute_action(req)
                            self.pub_success(True)
                        else:
                            self.pub_success(False)
                    else:
                        self.get_logger().error('No joint angles provided in command')
                        self.pub_success(False)
                
                elif command.get('type') == 'stop':
                    # Handle stop command
                    self.rc.stop()
                    self.pub_success(True)
                
                else:
                    self.get_logger().error(f'Unknown command type: {command.get("type")}')
                    self.pub_success(False)
                    
            except json.JSONDecodeError:
                self.get_logger().error('Invalid JSON in command')
                self.pub_success(False)
            except Exception as e:
                self.get_logger().error(f'Error processing command: {str(e)}')
                self.pub_success(False)

    def pub_success(self, success: bool):
        """
        Publish execution result
        """
        msg = String()
        msg.data = json.dumps({"success": success})
        self.response_received.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    rt = RobotTest()
    try:
        rclpy.spin(rt)
    except KeyboardInterrupt:
        pass
    finally:
        rt.rc.stop()
        rt.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main() 