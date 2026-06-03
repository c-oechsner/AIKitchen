#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from ros2_custom_messages.msg import InteractionRequestMsg
from ros2_globals.common.topic import INTERACTION_TOPICS

class InteractionManager(Node):
    """
    ROS2 Interaction Manager Node

    Listens to /interaction/request (InteractionRequestMsg) and
    publishes to /interaction/input (String)
    """

    def __init__(self):
        super().__init__('interaction_manager')

        # Subscriber to interaction requests
        self.request_subscription = self.create_subscription(
            InteractionRequestMsg,
            INTERACTION_TOPICS.REQUEST.value,
            self.request_callback,
            10
        )

        # Publisher for interaction input
        self.input_publisher = self.create_publisher(
            InteractionRequestMsg,
            INTERACTION_TOPICS.INPUT.value,
            10
        )

        self.get_logger().info('Interaction Manager started')
        self.get_logger().info(f'Listening on: {INTERACTION_TOPICS.REQUEST.value}')
        self.get_logger().info(f'Publishing to: {INTERACTION_TOPICS.INPUT.value}')

    def request_callback(self, msg):
        """
        Handle incoming interaction requests

        Args:
            msg (InteractionRequestMsg): Request message with 'sender' and 'data' fields
        """
        self.get_logger().info(
            f'Received interaction request from "{msg.sender}": {msg.data}'
        )

        # Process the request and create input message
        # For now, we'll format it as "sender: data"
        input_msg = InteractionRequestMsg()
        input_msg.sender = msg.sender
        input_msg.data = msg.data    # Publish to interaction input topic
        self.input_publisher.publish(input_msg)

        self.get_logger().info(f'Published to {INTERACTION_TOPICS.INPUT.value}: {input_msg.data}')


def main(args=None):
    """Main function to run the Interaction Manager node"""
    rclpy.init(args=args)

    interaction_manager = InteractionManager()

    try:
        rclpy.spin(interaction_manager)
    except KeyboardInterrupt:
        pass
    finally:
        interaction_manager.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
