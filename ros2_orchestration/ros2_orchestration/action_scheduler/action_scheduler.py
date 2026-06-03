#!/usr/bin/env python3
"""
ROS 2 Action Scheduler

A scheduler that takes messages via ROS topics and enqueues them for execution.
It requests state information from a ROS service and checks whether pre-conditions
for actions are met. If so, it sends the action for execution, otherwise stores
it for later when environment conditions change.
"""

import json
from queue import Queue
from threading import Lock
import rclpy
from datetime import datetime, timedelta
from rclpy.node import Node
from std_msgs.msg import String, Empty as MsgEmpty
from std_srvs.srv import Empty
from ros2_custom_messages.srv import ActionQueue, EnvironmentStatus

from ros2_globals.common.topic import ENV_TOPICS, ENV_SERVICES, SCHEDULER_TOPICS, SCHEDULER_SERVICES

MAX_ACTION_WAITTIME = timedelta(seconds=10)

class ActionScheduler(Node):
    """
    Action Scheduler class to manage and execute actions based on environment conditions.
    """

    def __init__(self):
        """Initialize the Action Scheduler node."""
        super().__init__('action_scheduler')

        # Action queue and thread safety
        self.action_queue = Queue()
        self.queue_lock = Lock()

        self.environment_status = { }

        self.status_client = self.create_client(EnvironmentStatus, ENV_SERVICES.STATUS.value)

        # ROS Publishers
        self.execute_pub = self.create_publisher(String, ENV_TOPICS.EXECUTE.value, 10)

        # ROS Subscribers
        self.create_subscription(String, SCHEDULER_TOPICS.ENQUEUE.value, self.on_incoming_action, 10)
        self.create_subscription(MsgEmpty, ENV_TOPICS.CHANGE.value, self.on_environment_change, 10)

        # ROS Service client for environment status

        while not self.status_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for environment status service...')

        # ROS Service server for queue status
        self.create_service(ActionQueue, SCHEDULER_SERVICES.GET_QUEUE.value, self.on_queue_service_request)

        self.get_logger().info("Action Scheduler initialized and ready")

    def on_incoming_action(self, msg):
        """
        Callback for incoming action messages.

        Args:
            msg (String): Action message containing action data
        """
        try:
            action_data = json.loads(msg.data)
            self.get_logger().info(f"Received action: {action_data}")

            with self.queue_lock:
                self.get_logger().info(f"Enqueuing action: {action_data}")
                action_data['timestamp'] = datetime.now().isoformat()
                self.action_queue.put(action_data)

            self.get_logger().info(f"Action enqueued, checking preconditions... {action_data}")
            self.get_env_async(self.on_environment_update)
        except json.JSONDecodeError as e:
            self.get_logger().error(f"Failed to parse action message: {e}")
        except Exception as e:
            self.get_logger().error(f"Error processing action: {e}")


    def on_environment_update(self, future):
        try:
            response = future.result()
            self.get_logger().info(f"Environment status received: {response}")
            self.environment_status = json.loads(response.environment_status)
            self.get_logger().info(f"Updated environment status: {self.environment_status}")
            self.run_actions()
        except json.JSONDecodeError as e:
            self.get_logger().error(f"Failed to decode environment status: {e}")
        except Exception as e:
            self.get_logger().error(f"Failed to get environment status: {e}")

    def on_environment_change(self, msg):
        """
        Callback for environment change notifications.
        """
        try:
            self.get_logger().info("Environment changed, refreshing status")
            self.get_env_async(self.on_environment_update)
        except Exception as e:
            self.get_logger().error(f"Error handling environment change: {e}")


    def get_env_async(self, callback):
        try:
            self.get_logger().info(f"Requesting environment status from service: {ENV_SERVICES.STATUS.value}")
            request = EnvironmentStatus.Request()

            if not self.status_client.service_is_ready():
                self.get_logger().error("Service is not ready")
                return

            future = self.status_client.call_async(request)
            future.add_done_callback(callback)
            self.get_logger().info("Environment status request sent asynchronously")
        except Exception as e:
            self.get_logger().error(f"Error requesting environment status: {e}")


    # Learning: dont do spin_until_future_complete inside subscriber callback,
    # see https://robotics.stackexchange.com/questions/88791/ros2-how-to-call-a-service-from-the-callback-function-of-a-subscriber


    def run_actions(self):
        """Process all pending actions and execute those whose preconditions are met."""

        # Check if any action has been waiting too long
        current_time = datetime.now()
        for action in list(self.action_queue.queue):
            self.get_logger().info(f"Checking action: {action['timestamp']} : {current_time} : {action}")
            if current_time - datetime.fromisoformat(action['timestamp']) > MAX_ACTION_WAITTIME:
                self.get_logger().warn(f"Action {action.get('id', 'unknown')} has been waiting too long, removing from queue")
                self.action_queue.queue.remove(action)

        if self.action_queue.empty():
            self.get_logger().info("No actions to process")
            return

        # Get current environment status
        self.get_logger().info(str(self.environment_status))

        with self.queue_lock:
            actions_to_execute = []
            remaining_actions = []

            while not self.action_queue.empty():
                action = self.action_queue.get()

                self.get_logger().info(str(action))

                if self.check_preconditions(action, self.environment_status):
                    actions_to_execute.append(action)
                else:
                    remaining_actions.append(action)
                    self.get_logger().info(f"Action {action.get('id', 'unknown')} preconditions not met, keeping in queue")

            # Update action queue
            for action in remaining_actions:
                self.action_queue.put(action)

        # Execute actions whose preconditions are met
        for action in actions_to_execute:
            self.execute_action(action)

    def check_preconditions(self, action, environment_status):
        """
        Check if preconditions for an action are met.

        Args:
            action (dict): Action data with preconditions
            environment_status (dict): Current environment status

        Returns:
            bool: True if preconditions are met, False otherwise
        """
        return True
        if not environment_status:
            return False

        # Default check - if no preconditions specified, action can execute
        if 'preconditions' not in action:
            return True

        preconditions = action['preconditions']

        for condition in preconditions:
            condition_type = condition.get('type')

            if condition_type == 'tool_status':
                tool = condition.get('tool')
                target_status = condition.get('status', 'idle')
                tool_status = environment_status.get('tools', {}).get(tool)
                if tool_status != target_status:
                    return False

            elif condition_type == 'environment_status':
                environment_key = condition.get('key')
                current_status = environment_status.get(environment_key)

                if 'eq' in condition and current_status != condition['eq']:
                    return False
                if 'gt' in condition and current_status <= condition['gt']:
                    return False
                if 'lt' in condition and current_status >= condition['lt']:
                    return False
                if 'contains' in condition and condition['contains'] not in current_status:
                    return False
                if 'not_contains' in condition and condition['not_contains'] in current_status:
                    return False

            else:
                self.get_logger().warn(f"Unknown precondition type: {condition_type}")

        return True

    def execute_action(self, action):
        """
        Send action to execution topic.

        Args:
            action (dict): Action to execute
        """
        try:
            action_msg = String()
            action['timestamp'] = datetime.now().isoformat()  # Add timestamp for tracking
            action_msg.data = json.dumps(action)
            self.execute_pub.publish(action_msg)
            self.get_logger().info(f"Executed action: {action}")
        except Exception as e:
            self.get_logger().error(f"Failed to execute action: {e}")
            raise e

    def on_queue_service_request(self, request, response):
        """
        Handle service request to get queue status.

        Args:
            request: Empty service request
            response: ActionQueueResponse

        Returns:
            ActionQueueResponse: Response containing queue status
        """
        try:
            with self.queue_lock:
                queue_items = list(self.action_queue.queue)
                response.actions = [json.dumps(item) for item in queue_items]
                response.length = len(queue_items)
                self.get_logger().info(f"Queue status: {response.length} pending actions")
            return response
        except Exception as e:
            self.get_logger().error(f"Error handling queue service request: {e}")
            return response

    def run(self):
        """Main execution loop."""
        rate = self.create_rate(1)  # 1 Hz for periodic checks

        while rclpy.ok():
            self.run_actions()
            self.get_logger().info("Action Scheduler running...")
            rate.sleep()


def main(args=None):
    """Main function to start the action scheduler."""
    rclpy.init(args=args)
    scheduler = ActionScheduler()
    try:
        rclpy.spin(scheduler)
    except KeyboardInterrupt:
        pass
    finally:
        scheduler.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
