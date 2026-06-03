import time
import json
import rclpy
from std_msgs.msg import String

_logger = rclpy.logging.get_logger('homeassistant_utils')
_node = None


class _PublisherProxy:
    """Stable proxy so that 'from homeassistant_utils import homeassistant_publisher'
    keeps working after init() is called — the object identity never changes,
    only its internal _pub attribute is set later."""

    def __init__(self):
        self._pub = None

    def publish(self, data):
        if self._pub is None:
            raise RuntimeError(
                "homeassistant_publisher not initialised — "
                "call homeassistant.init_state_subscriber(node) before using tools"
            )
        msg = String()
        msg.data = data if isinstance(data, str) else str(data)
        self._pub.publish(msg)


homeassistant_publisher = _PublisherProxy()


def ha_state_callback(entity):
    def callback(data):
        nonlocal entity
        payload = json.loads(data.data)
        homeassistant_state.update_state(entity, payload)
    return callback


class HomeAssistantState:
    def __init__(self):
        self.state_dict = {}
        self.subscriber_dict = {}

    def update_state(self, key, value):
        self.state_dict[key] = value
        _logger.debug(f"\033[43mHomeAssistantState\033[0m State update for {key}")
        _logger.debug(str(value))

    @property
    def state(self):
        return self.state_dict

    def entity_exists(self, entity):
        return entity in self.state_dict

    def state_of(self, entity):
        return self.state_dict.get(entity, None)

    def get_subscriber(self, entity):
        return self.subscriber_dict.get(entity)

    def set_subscriber(self, entity):
        self.subscriber_dict[entity] = _node.create_subscription(
            String,
            f"/homeassistant/{entity.replace('.', '/')}/status",
            ha_state_callback(entity),
            10
        )


homeassistant_state = HomeAssistantState()


def init(node):
    global _node
    _node = node
    homeassistant_publisher._pub = node.create_publisher(String, '/homeassistant/request', 10)


def wait_for_homeassistant_response(success_message, failure_message, timeout_message, timeout=0):
    try:
        success, response = rclpy.wait_for_message(String, _node, '/homeassistant/response', time_to_wait=10)
        if success:
            _logger.info(f"\033[34mHomeassistant response: <{response}>\033[0m")
            response_data = json.loads(response.data)
            if response_data.get('success', False):
                time.sleep(timeout)
                return success_message
            else:
                _logger.info(f"\033[41;97mERROR:\033[0m {response_data.get('message', 'Unknown error')}")
                return failure_message
        return timeout_message
    except Exception:
        return timeout_message
