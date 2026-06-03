#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import usb.core
from mic_node.tuning import Tuning


class TalkerNode(Node):
    def __init__(self):
        super().__init__("talker")
        dev = usb.core.find(idVendor=0x2886, idProduct=0x0018)
        if dev is None:
            self.get_logger().warn("Microphone not found, exiting.")
        else:
            self.tuner = Tuning(dev)

        self.pub = self.create_publisher(String, "chatter", 10)

        timer_period = 0.1  # seconds
        self.timer = self.create_timer(timer_period, self.publish_status)

    def publish_status(self):
        msg = String()
        now = (
            self.get_clock().now().to_msg().sec
            + self.get_clock().now().to_msg().nanosec * 1e-9
        )
        msg.data = f"{now}:{self.tuner.direction}"
        self.get_logger().info(msg.data)
        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = TalkerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
