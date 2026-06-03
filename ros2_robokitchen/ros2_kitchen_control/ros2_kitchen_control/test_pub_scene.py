#!/usr/bin/env python3
import json
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class TestPublisher(Node):
    def __init__(self, messages):
        super().__init__('test_publisher')
        # Initialize the publisher
        self.test_pub = self.create_publisher(String, 'routine/play/id', 10)
        self.succ_sub = self.create_subscription(String, 'routine/play/response', self.success, 10)
        self.get_logger().info('TestPublisher initialized. Waiting to publish...')
        self.messages = messages
        self.index = 0
        time.sleep(1.0) # Allow time for the publisher to establish a connection
        self.publish_next()

    
    def publish_next(self):
        if self.index < len(self.messages):
            msg = self.messages[self.index]
            self.get_logger().info('Publishing message {self.index + 1}/{len(self.messages)}: {msg}')
            pub_msg = String()
            pub_msg.data = json.dumps(msg)
            self.test_pub.publish(pub_msg)
        else:
            self.get_logger().info("All messages sent. Shutting down.")
            rclpy.shutdown()

    def success(self, data):
        js = json.loads(data.data)
        self.get_logger().info
        self.get_logger().info(f"Received response: {js}")
        self.index += 1
        time.sleep(1.0)  # 等待 1 秒后发下一条
        self.publish_next()


def main(args=None):
    rclpy.init(args=args)
    messages = [
        {'id': '68f8e4fc45f9427fb7af33b0'},
        {'id': '68fa0998cf307e01b0c08f7d'},
        {'id': '68fa0450cf307e01b0c08f7c'}
    ]

    # Create an instance of the TestPublisher class
    test_publisher = TestPublisher(messages)

    # # message = {'id': '67e69bf878b15595ab26589f'}
    # # message = {'id': '68824017152e0ea07c91c246'}
    # # message = {'id': '68a30d09800fcfb137d6ff32'}
    # # message = {'id': '68a57a9e2d6945803af3e47c'}
    # message = {'id': '68af31ac52740cb8835b4cb7'}
    # print(message)
    # test_publisher.publish_message(message)

    rclpy.spin(test_publisher)

    test_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
