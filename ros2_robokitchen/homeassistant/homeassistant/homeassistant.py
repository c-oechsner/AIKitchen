import rclpy
import rclpy.duration
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException

import rclpy.timer
from std_msgs.msg import String
# from robo_intf.srv import Json
# from robo_intf.action import Progress
from rclpy.action import ActionClient

import json
import os
import requests
# from dotenv import load_dotenv


# load_dotenv()

ROSPY_DEFAULT_QUEUE_SIZE = 10

HOME_ASSISTANT_API_BASE_URL = os.getenv("HASS_URL", "http://localhost:8123")
HOME_ASSISTANT_AUTH_TOKEN = os.getenv("TOKEN", "")

# Default headers for the API call
DEFAULT_HEADERS = {
    "Authorization": f"Bearer {HOME_ASSISTANT_AUTH_TOKEN}",
    "Content-Type": "application/json",
}


# Specifies the allowed requests.
# Keys are available entity_ids.
# Values are dictionaries where keys are the available actions for the entity_id.
# Values are lists of strings that are the required parameters for the action.
# Optional parameters are passed along but need not be specified here.
AVAILABLE_DEVICES = {
    "light.robolab": {
        "turn_on": [ "entity_id" ],
        "turn_off":[ "entity_id" ],
    },
    "switch.coffee_maker_power": {
        "turn_on": [ "entity_id" ],
        "turn_off":[ "entity_id" ],
    },
    "switch.coffee_maker_program_espresso": {
        "turn_on": [ "entity_id" ],
    },
    "switch.oven_power": {
        "turn_on": [ "entity_id" ],
        "turn_off":[ "entity_id" ],
    }
}

global_state = { }

class HomeAssistant(Node):
    def __init__(self):
        super().__init__("homeassistant")
        self.get_logger().info("HA start")

        # define subscribers
        self.subscription = self.create_subscription(String, '/homeassistant/request', self.on_ha_request, ROSPY_DEFAULT_QUEUE_SIZE)
        self.subscription  # prevent unused variable warning


        self.response_publisher = self.create_publisher(String, '/homeassistant/response', ROSPY_DEFAULT_QUEUE_SIZE)

        self.full_state_publisher = self.create_publisher(String, '/homeassistant/status', ROSPY_DEFAULT_QUEUE_SIZE)
        # This still needs the "subscriber_listener" or should become a service i guess: , subscriber_listener=StateSubscribeListener()

        initial_states = self.update_global_state()
        if initial_states is None:
            self.get_logger.info("\033[41;97mFATAL:\033[0m Failed to initialize homeassistant node.")
            exit(1)
        self.entity_publishers = self.init_entity_state_publishers(initial_states)

        update_functions = [ ]

        for entity_id, publisher in self.entity_publishers.items():
            if entity_id not in AVAILABLE_DEVICES:
                continue

            def publish_status_update(entity=entity_id, pub=publisher):
                # rospy.loginfo(f'\033[43mStatus Update\033[0m for {entity}')
                new_state = self.get_entity_state(entity)

                if new_state is not None:
                    msg = String()
                    msg.data = json.dumps(new_state)
                    pub.publish(msg)
            update_functions.append(publish_status_update)

        for func in update_functions:
            self.create_timer(10.0, lambda: func())
            # rclpy.timer.Timer(rclpy.duration.Duration(seconds=10), lambda t, f=func: f())

        # Send one complete state update on startup
        msg = String()
        msg.data = json.dumps(initial_states)
        self.full_state_publisher.publish(msg)
        self.get_logger().info(f"Global state published.")

        # Send initial state for each entity on startup
        for entity_id, pub in self.entity_publishers.items():
            msg = String()
            msg.data = json.dumps(initial_states[entity_id])
            pub.publish(msg)

        self.get_logger().info(f"Homeassistant Node initialized.\nPublished state for {len(self.entity_publishers)} entities.")




    def send_request_to_ha(self, entity_id, action, params={ }):
        """
        Sends a HTTP request to Home Assistant to control a device.

        Args:
            entity_id (str): The entity_id of the device to control.
            action (str): The action to perform on the device.
            params (dict): Additional parameters to pass to the device.
        Returns:
            bool: True if the request was successful, False otherwise.
            str: Error message if the request was not successful.
        """
        if entity_id is None or action is None:
            return False, 'Failed to control home assistant: Incomplete command', None

        if entity_id not in AVAILABLE_DEVICES:
            return False, 'Failed to control home assistant: Unknown device', None

        allowed_actions = AVAILABLE_DEVICES[entity_id]

        if action not in allowed_actions:
            return False, 'Failed to control home assistant: Unknown action', None

        required_params = allowed_actions[action]
        for param in required_params:
            if param not in params:
                return False, f'Missing parameter {param}', None

        if "entity_id" not in params:
            params["entity_id"] = entity_id

        device, device_name = entity_id.split(".")

        uri = f"{HOME_ASSISTANT_API_BASE_URL}/api/services/{device}/{action}"

        response = requests.post(uri, json=params, headers=DEFAULT_HEADERS)
        self.get_logger().info(f"\033[46mHA Response:\033[0m {response.status_code}")
        if response.status_code != 200:
            return False, f"Unable to reach home assistant", None

        state_changes = response.json()

        return True, None, state_changes

    def on_ha_request(self, data):
        """
        Callback function for the /homeassistant/request topic.
        Handles the request to control a device in Home Assistant.
        Validates the request and sends it to Home Assistant.
        Response is published to /homeassistant/response.
        Reponse is a JSON object with a `success` flag (boolean) and an
        optional `message` (string).
        """
        action_request = json.loads(data.data)

        # Required values
        entity_id = action_request.get("entity_id")
        action = action_request.get("action")

        self.get_logger().info(f"\033[46mHA Request:\033[0m {entity_id} - {action}")

        if entity_id is None or action is None:
            self.get_logger().error("\033[41;97mERROR:\033[0m entity_id or action missing.\nReceived:\n\t%s" % '\n\t'.join(action_request.keys()))
            msg = String()
            msg.data = json.dumps({ "success": False, "message": "Failed to control home assistant: Incomplete command" })
            self.response_publisher.publish(msg)

        if entity_id not in AVAILABLE_DEVICES.keys():
            self.get_logger().error(f"\033[41;97mERROR:\033[0m entity_id {entity_id} not allowed.")
            msg = String()
            msg.data = json.dumps({ "success": False, "message": "Failed to control home assistant: Unknown device" })
            self.response_publisher.publish(msg)

        if action not in AVAILABLE_DEVICES[entity_id].keys():
            self.get_logger().error(f"\033[41;97mERROR:\033[0m action {action} not allowed for entity_id {entity_id}.")
            msg = String()
            msg.data = json.dumps({ "success": False, "message": "Failed to control home assistant: Unknown action" })
            self.response_publisher.publish(msg)

        # Collect all parameters except action
        params = { key: value for key, value in action_request.items() if key not in [ "action" ] }

        is_success, error_msg, state_changes = self.send_request_to_ha(entity_id, action, params)

        if not is_success:
            self.get_logger().error(f"\033[41;97mERROR:\033[0m {error_msg}")
            msg = String()
            msg.data = json.dumps({ "success": False, "message": error_msg })
            self.response_publisher.publish(msg)
        else:
            msg = String()
            msg.data = json.dumps({ "success": True })
            self.response_publisher.publish(msg)

            self.get_logger().info('\033[43mUpdating states\033[0m')
            for state_change in state_changes:
                changed_entity = state_change['entity_id']
                new_state = { **global_state[changed_entity], **state_change }
                self.get_logger().info(f'\033[43m{changed_entity}\033[0m {new_state}')
                global_state[changed_entity] = new_state
                msg = String()
                msg.data = json.dumps(new_state)
                self.entity_publishers[changed_entity].publish(msg)
    def update_global_state(self):
        """
        Get the current state of all entities in Home Assistant.
        """
        uri = f"{HOME_ASSISTANT_API_BASE_URL}/api/states"

        response = requests.get(uri, headers=DEFAULT_HEADERS)
        if response.status_code != 200:
            self.get_logger().error(f"\033[41;97mERROR:\033[0mFailed to get homeassistant states: {response.status_code}")
            return None

        self.get_logger().debug(f"\033[42;97mSUCCESS:\033[0m Retrieved HA state.")
        states = response.json()

        for state in states:
            global_state[state['entity_id']] = state

        return global_state

    def get_entity_state(self, entity_id):
        uri = f"{HOME_ASSISTANT_API_BASE_URL}/api/states/{entity_id}"

        response = requests.get(uri, headers=DEFAULT_HEADERS)

        if response.status_code != 200:
            self.get_logger().gerror(f"\033[41;97mERROR:\033[0mFailed to get homeassistant status for {entity_id}: {response.status_code}")
            return None

        self.get_logger().debug(f"\033[42;97mSUCCESS:\033[0m Retrieved HA state for {entity_id}.")
        return response.json()


    def init_entity_state_publishers(self, ha_entity_states):
        """
        Get all entities from Home Assistant and create publishers for them.

        Returns:
            dict: A dictionary of publishers for each entity_id.
        """
        publishers = { }

        for entity_id in ha_entity_states.keys():
            topic_entity = entity_id.replace(".", "/")
            topic_string = f"/homeassistant/{topic_entity}/status"
            publishers[entity_id] = self.create_publisher(String, '/homeassistant/response', ROSPY_DEFAULT_QUEUE_SIZE)

        return publishers


def main(args=None):
    try:
        rclpy.init(args=args)
        xClient = HomeAssistant()
        rclpy.spin(xClient)

    except (KeyboardInterrupt, ExternalShutdownException):
        xClient.get_logger().info('Subscriber stopped.')
        xClient.destroy_node()
        #rclpy.shutdown()  # not needed, shutdown is called by the executor

if __name__ == '__main__':
    main()
