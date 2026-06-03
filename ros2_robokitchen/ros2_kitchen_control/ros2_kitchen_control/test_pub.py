#!/usr/bin/env python3
import json
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class TestPublisher(Node):
    def __init__(self):
        super().__init__("test_publisher")
        # Declare and read the 'id' parameter passed via --ros-args --param id:=<value>
        try:
            self.declare_parameter("id", "")
            # get_parameter returns a Parameter; get string safely
            self.rid = self.get_parameter("id").get_parameter_value().string_value
        except Exception:
            self.get_logger().error("Failed to get 'id' parameter.")
            self.rid = ""
        if self.rid:
            self.get_logger().info(f"Got parameter id: {self.rid}")

        # Initialize the publisher
        self.test_pub = self.create_publisher(String, "routine/play/id", 10)
        self.succ_sub = self.create_subscription(
            String, "routine/play/response", self.success, 10
        )
        self.get_logger().info("TestPublisher initialized. Waiting to publish...")
        time.sleep(1.0)  # Allow time for the publisher to establish a connection

    def success(self, data):
        js = json.loads(data.data)
        self.get_logger().info(js)
        self.get_logger().info("Received response. Shutting down.")
        rclpy.shutdown()

    def publish_message(self, message):
        # Publish the message
        self.get_logger().info("Publishing exec_id...")
        pub_msg = String()
        pub_msg.data = json.dumps(message)
        self.test_pub.publish(pub_msg)
        self.get_logger().info('Message "TestScenario" published on /routine/play/id')


def main(args=None):
    rclpy.init(args=args)
    # Create an instance of the TestPublisher class
    test_publisher = TestPublisher()

    # If an `id` param was provided to the node use it, otherwise fall back to default
    if getattr(test_publisher, "rid", ""):
        message = {"id": test_publisher.rid}
        test_publisher.publish_message(message)
        rclpy.spin(test_publisher)

    else:
        # default message id (kept for compatibility)
        # message = {"id": "6942c8238a1fd65d36427957"}
        # rclpy.get_logger().info("No id parameter provided. Exiting without publishing.")
        pass
    
    test_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
