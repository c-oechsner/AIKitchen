import enum
import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String, Empty
from ros2_custom_messages.srv import EnvironmentStatus  # Import the custom service
from ros2_custom_messages.msg import EntityMsg  # Import the custom message

from ros2_globals.common.topic import ENV_TOPICS, ENV_SERVICES


class TOOL_STATUS(enum.Enum):
    IDLE = 'idle'
    BUSY = 'busy'
    ERROR = 'error'


class EnvironmentController(Node):
    """
    Environment Controller to manage and monitor the state of the environment.

    Receives updates from arbitrary other nodes via ENV_TOPICS.UPDATE and stores the state.

    Provides a service to get the current environment status via ENV_SERVICES.STATUS.

    On new data, it checks if the environment has changed and publishes a change event on ENV_TOPICS.CHANGE.
    """
    def __init__(self):
        super().__init__('environment_controller')
        self.environment_status = {}

        self.change_pub = self.create_publisher(Empty, ENV_TOPICS.CHANGE.value, 10)
        self.create_subscription(EntityMsg, ENV_TOPICS.UPDATE.value, self.update_environment_status, 10)
        self.create_service(EnvironmentStatus, ENV_SERVICES.STATUS.value, self.get_environment_status)
        self.get_logger().info("Environment Controller initialized and ready")

    def update_environment_status(self, msg):
        """
        Callback to update the environment state based on incoming EntityMsg messages.

        Args:
            msg (EntityMsg): Incoming entity message containing environment data.
        """
        try:
            entity_name = msg.name
            entity_status = msg.status
            entity_type = msg.type

            self.get_logger().info(f"Received update from entity: {entity_name} (type: {entity_type})")

            # Store entity information
            if entity_name not in self.environment_status:
                self.environment_status[entity_name] = {}

            # Track if anything changed
            changed = False

            # Update basic entity info
            if self.environment_status[entity_name].get('status') != entity_status:
                self.environment_status[entity_name]['status'] = entity_status
                changed = True

            if self.environment_status[entity_name].get('type') != entity_type:
                self.environment_status[entity_name]['type'] = entity_type
                changed = True

            # Update sensor data
            if entity_type == 'sensor' or msg.sensors:
                if 'sensors' not in self.environment_status[entity_name]:
                    self.environment_status[entity_name]['sensors'] = {}

                for sensor in msg.sensors:
                    old_value = self.environment_status[entity_name]['sensors'].get(sensor.key)
                    if old_value != sensor.value:
                        self.environment_status[entity_name]['sensors'][sensor.key] = sensor.value
                        changed = True
                        self.get_logger().info(f"Sensor {entity_name}.{sensor.key} updated: {sensor.value}")

            # Update actuator data
            if entity_type == 'actuator' or msg.actuators:
                if 'actuators' not in self.environment_status[entity_name]:
                    self.environment_status[entity_name]['actuators'] = {}

                for actuator in msg.actuators:
                    actuator_key = actuator.name
                    actuator_info = {
                        'status': actuator.status,
                        'description': actuator.description,
                        'parameters': actuator.parameters
                    }

                    old_info = self.environment_status[entity_name]['actuators'].get(actuator_key)
                    if old_info != actuator_info:
                        self.environment_status[entity_name]['actuators'][actuator_key] = actuator_info
                        changed = True
                        self.get_logger().info(f"Actuator {entity_name}.{actuator_key} updated: {actuator.status}")

            if changed:
                self.publish_change_event()

            # self.get_logger().debug(f"Current environment status: {self.environment_status}")

        except Exception as e:
            self.get_logger().error(f"Failed to process entity update: {e}")
            import traceback
            self.get_logger().error(f"Traceback: {traceback.format_exc()}")

    def publish_change_event(self):
        """
        Publish a change event to notify other nodes of the environment state change.
        """
        self.get_logger().info("Environment changed. Broadcasting...")
        self.change_pub.publish(Empty())

    def get_environment_status(self, request, response):
        """
        Service to get the current environment status.

        Returns:
            String: JSON string of the current environment state.
        """
        self.get_logger().info(f"Providing current environment status. {self.environment_status}")
        response.environment_status = json.dumps(self.environment_status)
        self.get_logger().info(f"Environment status provided: {response}")
        return response


def main(args=None):
    rclpy.init(args=args)
    node = EnvironmentController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
