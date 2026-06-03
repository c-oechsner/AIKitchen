import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json

class HomeAssistantRequestPublisher(Node):
    def __init__(self):
        super().__init__('homeassistant_request_publisher')
        self.publisher_ = self.create_publisher(String, '/homeassistant/request', 10)
        timer_period = 2.0  # seconds
        self.timer = self.create_timer(timer_period, self.publish_message)
        self.count = 0

    def publish_message(self):
        msg = String()
        msg.data = json.dumps({"entity_id":"light.robolab", "action": "turn_on"})
        self.publisher_.publish(msg)
        self.get_logger().info(f'Published: "{msg.data}"')
        self.count += 1

def main(args=None):
    rclpy.init(args=args)
    publisher_node = HomeAssistantRequestPublisher()
    rclpy.spin(publisher_node)
    publisher_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
