#!/usr/bin/env python3
"""
Test client for ROS2 Home Assistant Node

This script demonstrates how to interact with the Home Assistant node.
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json
import time


class HomeAssistantTestClient(Node):
    """Test client for Home Assistant ROS2 node."""

    def __init__(self):
        super().__init__('ha_test_client')

        # Publishers
        self.request_pub = self.create_publisher(String, '/homeassistant/request', 10)

        # Subscribers
        self.create_subscription(String, '/homeassistant/response', self.on_response, 10)
        self.create_subscription(String, '/homeassistant/status', self.on_status_update, 10)

        self.get_logger().info("Home Assistant Test Client initialized")

    def on_response(self, msg):
        """Handle responses from Home Assistant node."""
        try:
            response = json.loads(msg.data)
            if response.get("success"):
                self.get_logger().info("✅ Command successful")
            else:
                self.get_logger().error(f"❌ Command failed: {response.get('message', 'Unknown error')}")
        except json.JSONDecodeError:
            self.get_logger().error("Invalid JSON in response")

    def on_status_update(self, msg):
        """Handle status updates from Home Assistant."""
        try:
            status = json.loads(msg.data)
            self.get_logger().info(f"📊 Status update received ({len(status)} entities)")
        except json.JSONDecodeError:
            self.get_logger().error("Invalid JSON in status update")

    def send_command(self, entity_id: str, action: str, **kwargs):
        """
        Send a command to Home Assistant.

        Args:
            entity_id: The Home Assistant entity ID
            action: The action to perform
            **kwargs: Additional parameters
        """
        command = {
            "entity_id": entity_id,
            "action": action,
            **kwargs
        }

        msg = String()
        msg.data = json.dumps(command)

        self.get_logger().info(f"🚀 Sending command: {entity_id} -> {action}")
        self.request_pub.publish(msg)

    def run_test_sequence(self):
        """Run a sequence of test commands."""
        test_commands = [
            ("light.robolab", "turn_on"),
            ("switch.coffee_maker_power", "turn_on"),
            ("switch.coffee_maker_program_espresso", "turn_on"),
            ("light.robolab", "turn_off"),
            ("switch.coffee_maker_power", "turn_off"),
        ]

        self.get_logger().info("Starting test sequence...")

        for i, (entity_id, action) in enumerate(test_commands, 1):
            self.get_logger().info(f"Test {i}/{len(test_commands)}")
            self.send_command(entity_id, action)
            time.sleep(3)  # Wait between commands

        self.get_logger().info("Test sequence completed!")


def main(args=None):
    """Main function."""
    rclpy.init(args=args)

    try:
        client = HomeAssistantTestClient()

        # Wait a moment for connections to establish
        time.sleep(2)

        # Run test sequence
        client.run_test_sequence()

        # Keep spinning to receive responses
        rclpy.spin(client)

    except KeyboardInterrupt:
        pass
    finally:
        rclpy.shutdown()


if __name__ == '__main__':
    main()
