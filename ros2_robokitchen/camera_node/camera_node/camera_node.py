#!/usr/bin/env python3
import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import time


class CameraStream(Node):

    def __init__(self):
        super().__init__("camera_node")

        self.declare_parameter("camera_id", 0)
        camera_id = self.get_parameter("camera_id").value
        self.get_logger().info(f"Using camera ID: {camera_id}")

        self.br = CvBridge()
        self.finished = False

        self.camera = None
        while self.camera is None:
            cap = cv2.VideoCapture(camera_id)
            if cap.isOpened():
                self.get_logger().info("Camera available and open")
                self.camera = cap
            else:
                cap.release()
                self.get_logger().warning("No camera available, retrying in 1 s")
                time.sleep(1)

        topic = f"/camera/cam{camera_id}/image_color"
        self.image_publisher = self.create_publisher(Image, topic, 10)
        self.get_logger().info(f'Publishing on "{topic}"')

        self.timer = self.create_timer(1.0, self._timer_callback)

    def _timer_callback(self):
        if not rclpy.ok() or self.finished:
            return

        ret, frame = self.camera.read()
        if not ret:
            self.get_logger().warning("Failed to grab frame, retrying")
            return

        msg = self.br.cv2_to_imgmsg(frame, encoding="bgr8")
        self.image_publisher.publish(msg)
        self.get_logger().debug("Published image frame")

    def start(self):
        self.get_logger().info("Starting camera stream loop...")

    def stop(self):
        self.finished = True
        self.camera.release()
        self.get_logger().info("Camera released, node shutting down.")

def main(args=None):
    rclpy.init(args=args)
    node = CameraStream()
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
