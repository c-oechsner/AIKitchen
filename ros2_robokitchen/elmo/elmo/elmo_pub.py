#! /usr/bin/env python3
import time
import datetime

import rclpy
from rclpy.node import Node
from std_msgs.msg import UInt32, Float32, Empty, Int32

from elmo_helper import ROSElmoStatus


class ElmoTester(Node):
    def __init__(self, element):
        super().__init__('elmo_tester')

        if element not in ["lift", "carriage"]:
            self.get_logger().error("Not a valid element of the carriage")
            rclpy.shutdown()
            return

        self.element = element
        self.carriage_id = "1"
        self.current_position = 0.0
        self.current_state = None

        # Subscribers
        self.create_subscription(Int32, f'/elmo/id{self.carriage_id}/{self.element}/status', self.update_state, 10)
        self.create_subscription(Float32, f'/elmo/id{self.carriage_id}/{self.element}/position/get', self.update_pos, 10)

        # Publishers
        self.move_pub = self.create_publisher(Float32, f'/elmo/id{self.carriage_id}/{self.element}/position/set', 10)
        self.speed_pub = self.create_publisher(Float32, f'/elmo/id{self.carriage_id}/{self.element}/speed/set', 10)
        self.stop_pub = self.create_publisher(Empty, f'/elmo/id{self.carriage_id}/{self.element}/stop', 10)
        self.calibrate_pub = self.create_publisher(Empty, f'/elmo/id{self.carriage_id}/{self.element}/calibrate', 10)

        # Wait for connections
        self.get_logger().info("Waiting for topic subscriptions to be established...")
        time.sleep(1)

        self.run_test()

    def run_test(self):
        movement_delta = 1.0
        self.speed_pub.publish(Float32(data=0.5))
        self.get_logger().info(f"Current position: {self.current_position}")

        yn = input(f'Current position is {self.current_position}. Go to {self.current_position + movement_delta}? (y/n): ')
        if yn.strip().lower() == 'y':
            self.move_pub.publish(Float32(data=5.0))  # Example value
            self.finish_move_waiter(timeout_s=5)
        else:
            self.get_logger().info("Aborting movement.")

        self.get_logger().info("Sending stop...")
        self.stop_pub.publish(Empty())
        time.sleep(1)
        rclpy.shutdown()

    def update_pos(self, msg: Float32):
        self.current_position = msg.data

    def update_state(self, msg: Int32):
        self.current_state = ROSElmoStatus(msg.data)

    def finish_move_waiter(self, timeout_s=5):
        start_time = datetime.datetime.now()

        # Wait for movement to start
        while self.current_state != ROSElmoStatus.Moving and (
            datetime.datetime.now() - start_time < datetime.timedelta(seconds=timeout_s)
        ):
            self.get_logger().info("Waiting for movement to start...")
            time.sleep(0.1)

        start_time = datetime.datetime.now()

        # Wait for movement to finish
        while self.current_state not in [ROSElmoStatus.Idle, ROSElmoStatus.Idle_Success] and (
            datetime.datetime.now() - start_time < datetime.timedelta(seconds=timeout_s)
        ):
            self.get_logger().info("Waiting for movement to finish...")
            time.sleep(0.1)


def main(args=None):
    rclpy.init(args=args)
    tester = ElmoTester("carriage")
    try:
        rclpy.spin(tester)
    except KeyboardInterrupt:
        pass
    finally:
        tester.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
