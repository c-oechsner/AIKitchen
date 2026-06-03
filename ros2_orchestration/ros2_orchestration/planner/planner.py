import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Empty
from ros2_custom_messages.srv import ActionQueue
import ros2_orchestration.agent_interface.llm as llm
from ros2_custom_messages.srv import EnvironmentStatus  # Import the custom service
import ros2_orchestration.planner.prompt_template as prompt_template
from ros2_custom_messages.msg import InteractionRequestMsg
from ros2_globals.common.topic import INTERACTION_TOPICS

from ros2_globals.common.topic import ENV_SERVICES, SCHEDULER_TOPICS, SCHEDULER_SERVICES


class Planner(Node):
    """
    Planner class to take user input, decide on actions, and send them to the action scheduler.
    """

    def __init__(self):
        super().__init__('planner')

        # Instance variables to store state during async processing
        self.current_user_input = None
        self.current_environment_status = None

        # ROS Subscriber for user input
        self.create_subscription(InteractionRequestMsg, INTERACTION_TOPICS.INPUT.value, self.on_user_input, 10)

        # ROS Publisher to send actions to the action scheduler
        self.action_pub = self.create_publisher(String, SCHEDULER_TOPICS.ENQUEUE.value, 10)

        # ROS Service client to get environment status
        self.status_client = self.create_client(EnvironmentStatus, ENV_SERVICES.STATUS.value)

        # Queue client
        self.queue_client = self.create_client(ActionQueue, SCHEDULER_SERVICES.GET_QUEUE.value)

        # Wait for the environment status service to be available
        while not self.status_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for environment status service...')
        self.get_logger().info(f"Environment status service is ready: {self.status_client.service_is_ready()}")

        while not self.queue_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for queue service...')
        self.get_logger().info(f"Queue service is ready: {self.queue_client.service_is_ready()}")

        self.get_logger().info("Planner initialized and ready")

    def on_user_input(self, msg):
        """
        Callback for user input messages.

        Args:
            msg (String): User input message
        """
        try:
            # user_input = json.loads(msg.data)
            user_input = msg.data
            self.get_logger().info(f"Received user input from {msg.sender}: {user_input}")

            # Store user input for async processing
            self.current_user_input = user_input
            
            # Start async service calls
            self.get_environment_status_async()

        except json.JSONDecodeError as e:
            self.get_logger().error(f"Failed to parse user input: {e}")
        except Exception as e:
            self.get_logger().error(f"Error processing user input: {e}")

    def get_environment_status_async(self):
        """
        Asynchronously request environment status and continue processing when done.
        """
        try:
            self.get_logger().info(f"Creating request for service: {ENV_SERVICES.STATUS.value}")
            request = EnvironmentStatus.Request()

            if not self.status_client.service_is_ready():
                self.get_logger().error("Service is not ready")
                return

            future = self.status_client.call_async(request)
            future.add_done_callback(self.on_environment_status_received)
            self.get_logger().info("Environment status request sent asynchronously")

        except Exception as e:
            self.get_logger().error(f"Error calling environment status service: {e}")
            import traceback
            self.get_logger().error(f"Traceback: {traceback.format_exc()}")

    def on_environment_status_received(self, future):
        """
        Callback when environment status is received.
        """
        try:
            if future.result() is not None:
                environment_status = json.loads(future.result().environment_status)
                self.get_logger().info(f"Current environment status: {environment_status}")

                # Now get scheduled actions
                self.get_scheduled_actions_async(environment_status)
            else:
                self.get_logger().error("Failed to call environment status service")

        except Exception as e:
            self.get_logger().error(f"Error processing environment status: {e}")

    def get_scheduled_actions_async(self, environment_status):
        """
        Asynchronously get scheduled actions and continue processing.
        """
        try:
            request = ActionQueue.Request()
            future = self.queue_client.call_async(request)

            # Store environment status for the next callback
            self.current_environment_status = environment_status

            future.add_done_callback(self.on_scheduled_actions_received)
            self.get_logger().info("Scheduled actions request sent asynchronously")

        except Exception as e:
            self.get_logger().error(f"Error calling action queue service: {e}")

    def on_scheduled_actions_received(self, future):
        """
        Callback when scheduled actions are received. Complete the processing.
        """
        self.get_logger().info("Scheduled actions received callback triggered")
        try:
            if future.result() is not None:
                scheduled_actions = future.result().actions

                # Now we have everything - do the planning
                actions = self.plan_actions(
                    self.current_user_input,
                    self.current_environment_status,
                    scheduled_actions
                )

                # Send actions to the action scheduler
                for action in actions:
                    self.send_action_to_scheduler(action)
                self.get_logger().info(f"Planned and sent {len(actions)} actions to the scheduler")
            else:
                self.get_logger().error("Failed to call action queue service")

        except Exception as e:
            self.get_logger().error(f"Error processing scheduled actions: {e}")

    def plan_actions(self, user_input, environment_status, scheduled_actions):
        """
        Decide on actions to take based on user input and environment status.

        Args:
            user_input (dict): User input data
            environment_status (dict): Current environment status

        Returns:
            list: List of actions with preconditions
        """
        try:
            self.get_logger().info("Starting LLM planning...")
            # Check if 'planner_model' exists.
            if 'planner_model:latest' not in llm.list_models():
                self.get_logger().error("LLM model 'planner_model' not found... Creating it now.")
                llm.create_model(
                    model_name='planner_model',
                    system_prompt=prompt_template.PLANNER_SYSTEM_PROMPT,
                    from_='llama3.2'
                )
                self.get_logger().info("LLM model 'planner_model' created successfully.")
            else:
                self.get_logger().info("LLM model 'planner_model' exists. Sending to chat...")
            response = llm.chat(
                model='planner_model',
                messages=[
                    {'role': 'user', 'content': prompt_template.create_planner_prompt(user_input, environment_status, scheduled_actions)},
                ]
            )
            self.get_logger().info(f"LLM response received")
            self.get_logger().info(f"LLM response content: {response.content if hasattr(response, 'content') else response}")

            # Handle response content
            if hasattr(response, 'content'):
                response_content = response.content
            elif hasattr(response, 'message') and hasattr(response.message, 'content'):
                response_content = response.message.content
            else:
                self.get_logger().error(f"Unexpected response format: {response}")
                return []

            # Parse JSON response
            try:
                actions = json.loads(response_content)
                self.get_logger().info(f"Parsed {len(actions)} actions from LLM")
                return actions
            except json.JSONDecodeError as e:
                self.get_logger().error(f"Failed to parse LLM response as JSON: {e}")
                self.get_logger().error(f"Raw response: {response_content}")
                return []

        except Exception as e:
            self.get_logger().error(f"Error in LLM planning: {e}")
            import traceback
            self.get_logger().error(f"Traceback: {traceback.format_exc()}")
            return []

    def send_action_to_scheduler(self, action):
        """
        Send an action to the action scheduler.

        Args:
            action (dict): Action to send
        """
        try:
            action_msg = String()
            action_msg.data = json.dumps(action)
            self.action_pub.publish(action_msg)
            self.get_logger().info(f"Sent action to scheduler: {action}")
        except Exception as e:
            self.get_logger().error(f"Failed to send action to scheduler: {e}")


def main(args=None):
    rclpy.init(args=args)
    node = Planner()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
