#!/usr/bin/env python3
"""
ROS2 Home Assistant Integration Node

This node bridges ROS2 and Home Assistant, providing:
- Device control via action requests
- Real-time status updates as EntityMsg
- Integration with the orchestration system

Migrated from ROS1 homeassistant-node to ROS2 with EntityMsg support.
"""

import os
import json
import requests
import threading
import time
from typing import Dict, Any, Optional, Tuple

import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from ros2_custom_messages.msg import EntityMsg, SensorMsg, ActuatorMsg
from .config import get_available_devices, is_device_allowed, is_action_allowed, get_required_parameters

from dotenv import load_dotenv


load_dotenv()


class HomeAssistantNode(Node):
    """
    ROS2 Home Assistant integration node.

    Provides device control and status monitoring for Home Assistant devices.
    """

    def __init__(self):
        super().__init__('homeassistant_node')

        # Load configuration
        self.ha_url = os.getenv('HASS_URL', 'http://localhost:8123')
        self.ha_token = os.getenv('TOKEN')

        if not self.ha_token:
            self.get_logger().error("Home Assistant TOKEN not found in environment variables!")
            raise ValueError("Missing Home Assistant TOKEN")

        self.headers = {
            "Authorization": f"Bearer {self.ha_token}",
            "Content-Type": "application/json",
        }

        # Available devices configuration
        self.available_devices = get_available_devices()

        # State storage
        self.global_state = {}
        self.entity_publishers = {}

        # ROS2 Publishers
        self.response_publisher = self.create_publisher(String, '/homeassistant/response', 10)
        self.full_state_publisher = self.create_publisher(String, '/homeassistant/status', 10)
        self.env_update_publisher = self.create_publisher(EntityMsg, '/environment/update', 10)

        # ROS2 Subscribers
        self.create_subscription(String, '/homeassistant/request', self.on_ha_request, 10)
        self.create_subscription(String, '/environment/execute', self.on_environment_execute, 10)

        # Initialize
        self.get_logger().info(f"Connecting to Home Assistant at: {self.ha_url}")

        if not self.update_global_state():
            self.get_logger().fatal("Failed to initialize Home Assistant connection!")
            raise ConnectionError("Cannot connect to Home Assistant")

        self.init_entity_publishers()

        # Start periodic state updates
        self.state_update_timer = self.create_timer(10.0, self.periodic_state_update)

        # Send initial state updates
        self.publish_full_state()
        self.publish_initial_entity_states()

        self.get_logger().info(f"Home Assistant Node initialized with {len(self.entity_publishers)} entities")

    def send_request_to_ha(self, entity_id: str, action: str, params: Dict[str, Any] = {}) -> Tuple[bool, Optional[str], Optional[list]]:
        """
        Send HTTP request to Home Assistant to control a device.

        Args:
            entity_id: The entity_id of the device to control
            action: The action to perform on the device
            params: Additional parameters to pass to the device

        Returns:
            Tuple of (success, error_message, state_changes)
        """
        if entity_id is None or action is None:
            return False, 'Incomplete command', None

        if entity_id not in self.available_devices:
            return False, f'Unknown device: {entity_id}', None

        allowed_actions = self.available_devices[entity_id]

        if action not in allowed_actions:
            return False, f'Unknown action: {action} for device: {entity_id}', None

        required_params = allowed_actions[action]
        for param in required_params:
            if param not in params:
                return False, f'Missing parameter: {param}', None

        if "entity_id" not in params:
            params["entity_id"] = entity_id

        device, device_name = entity_id.split(".")
        uri = f"{self.ha_url}/api/services/{device}/{action}"

        try:
            response = requests.post(uri, json=params, headers=self.headers, timeout=10)
            self.get_logger().info(f"HA Response: {response.status_code}")

            if response.status_code != 200:
                return False, f"HTTP {response.status_code}: Unable to reach Home Assistant", None

            state_changes = response.json()
            return True, None, state_changes

        except requests.exceptions.RequestException as e:
            return False, f"Request failed: {str(e)}", None

    def on_ha_request(self, msg: String):
        """
        Handle requests to control Home Assistant devices.

        Expected JSON format:
        {
            "entity_id": "light.robolab",
            "action": "turn_on",
            "brightness": 255  // optional parameters
        }
        """
        try:
            action_request = json.loads(msg.data)

            entity_id = action_request.get("entity_id")
            action = action_request.get("action")

            self.get_logger().info(f"HA Request: {entity_id} - {action}")

            if entity_id is None or action is None:
                error_msg = "entity_id or action missing"
                self.get_logger().error(error_msg)
                self.response_publisher.publish(String(data=json.dumps({
                    "success": False,
                    "message": f"Failed to control Home Assistant: {error_msg}"
                })))
                return

            if entity_id not in self.available_devices:
                error_msg = f"entity_id {entity_id} not allowed"
                self.get_logger().error(error_msg)
                self.response_publisher.publish(String(data=json.dumps({
                    "success": False,
                    "message": f"Failed to control Home Assistant: Unknown device"
                })))
                return

            if action not in self.available_devices[entity_id]:
                error_msg = f"action {action} not allowed for entity_id {entity_id}"
                self.get_logger().error(error_msg)
                self.response_publisher.publish(String(data=json.dumps({
                    "success": False,
                    "message": f"Failed to control Home Assistant: Unknown action"
                })))
                return

            # Collect all parameters except action
            params = {key: value for key, value in action_request.items() if key != "action"}

            is_success, error_msg, state_changes = self.send_request_to_ha(entity_id, action, params)

            if not is_success:
                self.get_logger().error(f"HA Request failed: {error_msg}")
                self.response_publisher.publish(String(data=json.dumps({
                    "success": False,
                    "message": error_msg
                })))
            else:
                self.response_publisher.publish(String(data=json.dumps({"success": True})))

                # Update states and publish EntityMsg
                if state_changes:
                    self.get_logger().info('Updating states after successful action')
                    for state_change in state_changes:
                        changed_entity = state_change['entity_id']
                        new_state = {**self.global_state.get(changed_entity, {}), **state_change}
                        self.global_state[changed_entity] = new_state

                        # Publish individual entity status
                        if changed_entity in self.entity_publishers:
                            self.entity_publishers[changed_entity].publish(
                                String(data=json.dumps(new_state))
                            )

                        # Publish as EntityMsg to environment
                        self.publish_entity_msg(changed_entity, new_state)

        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON in request: {str(e)}"
            self.get_logger().error(error_msg)
            self.response_publisher.publish(String(data=json.dumps({
                "success": False,
                "message": error_msg
            })))
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            self.get_logger().error(error_msg)
            self.response_publisher.publish(String(data=json.dumps({
                "success": False,
                "message": error_msg
            })))

    def on_environment_execute(self, msg: String):
        """
        Handle environment execution commands.

        Expected JSON format matches the /homeassistant/request format.
        """
        try:
            command = json.loads(msg.data)

            # Check if this is a Home Assistant command
            entity_id = command.get("entity_id") or command.get("actuator_name")
            action = command.get("action")

            if entity_id and entity_id in self.available_devices:
                self.get_logger().info(f"Environment execute: {entity_id} - {action}")

                # Forward to Home Assistant request handler
                self.on_ha_request(msg)

        except json.JSONDecodeError:
            self.get_logger().warn("Invalid JSON in environment execute command")
        except Exception as e:
            self.get_logger().error(f"Error processing environment execute: {str(e)}")

    def update_global_state(self) -> bool:
        """
        Get the current state of all entities in Home Assistant.

        Returns:
            True if successful, False otherwise
        """
        uri = f"{self.ha_url}/api/states"

        try:
            response = requests.get(uri, headers=self.headers, timeout=10)
            if response.status_code != 200:
                self.get_logger().error(f"Failed to get HA states: HTTP {response.status_code}")
                return False

            self.get_logger().debug("Successfully retrieved HA states")
            states = response.json()

            for state in states:
                self.global_state[state['entity_id']] = state

            return True

        except requests.exceptions.RequestException as e:
            self.get_logger().error(f"Failed to connect to Home Assistant: {str(e)}")
            return False

    def get_entity_state(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the current state of a specific entity.

        Args:
            entity_id: The entity to query

        Returns:
            Entity state dictionary or None if failed
        """
        uri = f"{self.ha_url}/api/states/{entity_id}"

        try:
            response = requests.get(uri, headers=self.headers, timeout=5)

            if response.status_code != 200:
                self.get_logger().error(f"Failed to get HA state for {entity_id}: HTTP {response.status_code}")
                return None

            return response.json()

        except requests.exceptions.RequestException as e:
            self.get_logger().error(f"Failed to get state for {entity_id}: {str(e)}")
            return None

    def init_entity_publishers(self):
        """
        Create individual publishers for each available entity.
        """
        for entity_id in self.available_devices.keys():
            if entity_id in self.global_state:
                topic_entity = entity_id.replace(".", "/")
                topic_string = f"/homeassistant/{topic_entity}/status"
                self.entity_publishers[entity_id] = self.create_publisher(String, topic_string, 10)

    def publish_entity_msg(self, entity_id: str, state: Dict[str, Any]):
        """
        Publish entity state as EntityMsg to the environment system.

        Args:
            entity_id: The Home Assistant entity ID
            state: The entity state dictionary
        """
        try:
            entity_msg = EntityMsg()
            entity_msg.name = f"ha_{entity_id.replace('.', '_')}"
            entity_msg.status = state.get('state', 'unknown')

            # Determine if it's a sensor or actuator
            if entity_id in self.available_devices:
                entity_msg.type = "actuator"

                # Add actuator capabilities
                for action in self.available_devices[entity_id].keys():
                    actuator_msg = ActuatorMsg()
                    actuator_msg.status = "idle"
                    actuator_msg.name = action
                    actuator_msg.description = f"{action.replace('_', ' ').title()} {entity_id}"
                    actuator_msg.parameters = json.dumps(self.available_devices[entity_id][action])
                    entity_msg.actuators.append(actuator_msg)
            else:
                entity_msg.type = "sensor"

            # Add current state as sensor data
            sensor_msg = SensorMsg()
            sensor_msg.key = "state"
            sensor_msg.value = str(state.get('state', 'unknown'))
            entity_msg.sensors.append(sensor_msg)

            # Add attributes as additional sensor data
            attributes = state.get('attributes', {})
            for key, value in attributes.items():
                if key in ['friendly_name', 'brightness', 'temperature', 'humidity']:
                    sensor_msg = SensorMsg()
                    sensor_msg.key = key
                    sensor_msg.value = str(value)
                    entity_msg.sensors.append(sensor_msg)

            self.env_update_publisher.publish(entity_msg)
            self.get_logger().debug(f"Published EntityMsg for {entity_id}")

        except Exception as e:
            self.get_logger().error(f"Failed to publish EntityMsg for {entity_id}: {str(e)}")

    def periodic_state_update(self):
        """
        Periodic callback to update entity states.
        """
        for entity_id in self.available_devices.keys():
            try:
                new_state = self.get_entity_state(entity_id)

                if new_state is not None:
                    # Update global state
                    old_state = self.global_state.get(entity_id, {})
                    self.global_state[entity_id] = new_state

                    # Publish individual entity status
                    if entity_id in self.entity_publishers:
                        self.entity_publishers[entity_id].publish(
                            String(data=json.dumps(new_state))
                        )

                    # Publish as EntityMsg if state changed
                    if old_state.get('state') != new_state.get('state'):
                        self.publish_entity_msg(entity_id, new_state)

            except Exception as e:
                self.get_logger().error(f"Error updating state for {entity_id}: {str(e)}")

    def publish_full_state(self):
        """
        Publish complete state update.
        """
        try:
            self.full_state_publisher.publish(String(data=json.dumps(self.global_state)))
            self.get_logger().info("Published full HA state")
        except Exception as e:
            self.get_logger().error(f"Failed to publish full state: {str(e)}")

    def publish_initial_entity_states(self):
        """
        Publish initial state for each entity on startup.
        """
        for entity_id, publisher in self.entity_publishers.items():
            if entity_id in self.global_state:
                try:
                    state = self.global_state[entity_id]
                    publisher.publish(String(data=json.dumps(state)))
                    self.publish_entity_msg(entity_id, state)
                except Exception as e:
                    self.get_logger().error(f"Failed to publish initial state for {entity_id}: {str(e)}")


def main(args=None):
    """Main function to start the Home Assistant node."""
    rclpy.init(args=args)

    try:
        node = HomeAssistantNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"Failed to start Home Assistant node: {e}")
    finally:
        rclpy.shutdown()


if __name__ == '__main__':
    main()
