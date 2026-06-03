#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from pixel_ring import pixel_ring
import json


class LedRing(Node):
    def __init__(self):
        super().__init__("led_ring_node")
        self.description = "LedRing: Control for the LED Ring of the ReSpeaker"

        self.declare_parameter("mic_id", 0)
        self.mic_id = self.get_parameter("mic_id").value
        self.get_logger().info(f"LedRing: Using microphone ID: {self.mic_id}")

        pixel_ring.set_brightness(10)
        pixel_ring.wakeup()

        self.get_logger().info("LedRing: Init End")

        self.create_subscription(
            String, f"mic/mic{self.mic_id}/status", self.on_mute_received, 10
        )

        self.get_logger().info("LedRing: Subscription created")

    def on_mute_received(self, msg):
        if not isinstance(msg, String):
            self.get_logger().warning("LedRing: Not a String received")
            return

        request = json.loads(msg.data)

        if request["muted"] == True:
            pixel_ring.set_color(r=255, g=0, b=0)
            self.get_logger().info("LedRing: Mic Muted")
        else:
            pixel_ring.listen()


def main(args=None):
    rclpy.init(args=args)

    node = LedRing()
    try:
        # spin drives the timer
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Keyboard interrupt, exiting.")
    except Exception as e:
        node.get_logger().error(f"Unexpected error: {e}")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
