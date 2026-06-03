import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient

from control_msgs.action import GripperCommand

class GripperCommandClient(Node):
    def __init__(self):
        super().__init__('gripper_command_client')
        self._action_client = ActionClient(
            self,
            GripperCommand,
            '/robotiq_gripper_controller/gripper_cmd'
        )

    def send_gripper_goal(self, position: float = 0.0, max_effort: float = 100.0):
        # self.get_logger().info('Waiting for action server...')
        self._action_client.wait_for_server()

        goal_msg = GripperCommand.Goal()
        goal_msg.command.position = position
        goal_msg.command.max_effort = max_effort

        self.get_logger().info(f'Sending goal: position={position}, max_effort={max_effort}')
        self._send_goal_future = self._action_client.send_goal_async(goal_msg)
        self._send_goal_future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().warn('Goal was rejected by server.')
            rclpy.shutdown()
            return

        self.get_logger().info('Goal accepted. Waiting for result...')
        self._get_result_future = goal_handle.get_result_async()
        self._get_result_future.add_done_callback(self._get_result_callback)

    def _get_result_callback(self, future):
        result = future.result().result
        self.get_logger().info(f'Gripper action finished with result: {result}')
        rclpy.shutdown()

def main():
    rclpy.init()
    node = GripperCommandClient()
    node.send_gripper_goal(position=0.0, max_effort=100.0)
    rclpy.spin(node)

if __name__ == '__main__':
    main()
