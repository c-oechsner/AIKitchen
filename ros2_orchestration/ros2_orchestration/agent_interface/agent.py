import time
import inspect
from ollama import Client
from std_msgs.msg import String, Float64
from ros2_custom_messages.msg import InteractionRequestMsg
from ros2_globals.common.topic import INTERACTION_TOPICS
import rclpy
from rclpy.node import Node
import json
from ..agent_interface import registry, llm as ollama_calls

ERROR_MSG = "ERROR - Cancel tools"

client = Client(
    # host='https://ollama.medien.ifi.lmu.de',
    host = 'http://127.0.0.1:11434'
)


class Agent:
    def __init__(self, model, name, node: Node = None):
        self.MODEL = model
        self.name = name

        self.history = []
        self.instruction = ""
        self.registry = registry.ToolRegistry()

        self.utterance_buffer = []
        self.is_generating = False

        self.node = node
        self._ollama_latency_pub = None
        if self.node:
            self.node.get_logger().info(f'\033[106;30m{self.name} initialized\033[0m')
            self._ollama_latency_pub = self.node.create_publisher(Float64, '/metrics/ollama_latency', 10)

    def add_to_history(self, message):
        self.history.append(message)
        if 'name' in message:
            name = message['name']
            content = message['content']
            if self.node:
                self.node.get_logger().debug(f'\033[106;30mTool call \033[0m <{name}>:\033[0m')
                self.node.get_logger().debug(f'\t\033[96mResult:\033[0m\t{str(content)}')
        else:
            role = message['role']
            content = message['content']
            if self.node:
                self.node.get_logger().info(f'\033[42;97m{role}:\033[0m {content}')

    def on_agent_call(self, data):
        """
        Callback function for the transcription subscriber.
        Buffer any incoming utterances if they cannot be processed immediately.
        Send the utterance to the LLM if it is not currently generating a response.
        """
        if isinstance(data, dict):
            self.utterance_buffer.append(data["data"])
        elif hasattr(data, "data"):
            self.utterance_buffer.append(data.data)
        else:
            self.utterance_buffer.append(str(data))

        if self.is_generating:
            return 'I am currently processing a request. Please wait.'

        self.instruction = ' '.join(self.utterance_buffer)
        if self.node:
            self.node.get_logger().info(f"\033[106;30mInstruction from {self.name} on agent call:\033[0m {self.instruction}")
        payload = {
            'role': 'user',
            'content': self.instruction,
        }

        self.add_to_history(payload)
        tool_call_responses = self.to_llm()

        self.utterance_buffer.clear()
        return tool_call_responses

    def to_llm(self):
        """
        Send the user utterance to the LLM and get a response.
        If the LLM calls a tool, call the tool function and send the result back to the LLM.
        """
        self.is_generating = True

        tool_call_results = []

        _t0 = time.time()
        response = ollama_calls.chat(
            model=self.MODEL,
            messages=self.history,
            tools=self.registry.tool_descriptions(),
        )
        _ollama_duration = time.time() - _t0
        if self._ollama_latency_pub:
            _m = Float64()
            _m.data = _ollama_duration
            self._ollama_latency_pub.publish(_m)

        str_response = str(response.message.content)
        if "parameters" in str_response:
            payload = {
                'role': 'assistant',
                'content': 'Something went wrong, please try again',
            }
            self.add_to_history(payload)
            self.is_generating = False
            if self.node:
                self.node.get_logger().info(f'\033[106;30mFAIL')
            return
        if response.message.tool_calls:
            for tool in response.message.tool_calls:
                if function_to_call := self.registry.get_tool_function(tool.function.name):
                    if self.node:
                        self.node.get_logger().info(f"Calling tool '{tool.function.name}'")
                    try:
                        valid = inspect.signature(function_to_call).parameters
                        filtered = {k: v for k, v in tool.function.arguments.items() if k in valid}
                        if len(filtered) < len(tool.function.arguments):
                            ignored = set(tool.function.arguments) - set(filtered)
                            if self.node:
                                self.node.get_logger().warn(
                                    f"Tool '{tool.function.name}': ignoring unexpected args {ignored}"
                                )
                        tool_call_result = function_to_call(**filtered)
                    except TypeError as e:
                        if self.node:
                            self.node.get_logger().error(
                                f"Tool '{tool.function.name}' called with bad args {dict(tool.function.arguments)}: {e}"
                            )
                        payload = {
                            'role': 'assistant',
                            'content': f'Tool {tool.function.name} was called with incorrect arguments. Please retry.',
                        }
                        self.add_to_history(payload)
                        self.is_generating = False
                        return "Tool call had wrong arguments."
                    if tool_call_result == ERROR_MSG:
                        if self.node:
                            self.node.get_logger().error(f"Tool '{tool.function.name}' failed.")
                        payload = {
                            'role': 'assistant',
                            'content': f'Something went wrong with {tool.function.name}, please try again',
                        }
                        self.add_to_history(payload)
                        self.is_generating = False
                        return "Tool calls resulted in an error."
                    tool_call_results.append(tool_call_result)
                    payload = {
                        'role': 'tool',
                        'content': str(tool_call_result),
                        'name': tool.function.name
                    }
                    self.add_to_history(payload)
                else:
                    if self.node:
                        self.node.get_logger().error(f"Tool '{tool.function.name}' not found.")
                    payload = {
                        'role': 'assistant',
                        'content': 'Something went wrong, please try again',
                    }
                    self.add_to_history(payload)

            self.is_generating = False
            return "\n".join(tool_call_results)
        else:
            self.is_generating = False
            return 'No tools were called.'


class SupervisorAgent(Agent):
    def __init__(self, model, name, node: Node = None):
        print("Starting supervisor agent.")
        super().__init__(model, name, node)
        self.node = node
        self.llm_publisher = None
        self.tts_publisher = None
        if self.node:
            self.init_publisher()

    def init_subscriber(self):
        if self.node:
            self.node.create_subscription(
                InteractionRequestMsg,
                INTERACTION_TOPICS.INPUT.value,
                self.on_agent_call,
                10
            )

    def init_publisher(self):
        self.llm_publisher = self.node.create_publisher(String, 'llm/conversation', 10)
        self.tts_publisher = self.node.create_publisher(String, 'tts/generate', 10)

    def add_to_history(self, message):
        super().add_to_history(message)
        if self.llm_publisher:
            msg = String()
            msg.data = json.dumps(message)
            self.llm_publisher.publish(msg)

    def to_llm(self):
        sub_tool_call_results = super().to_llm()
        _t0 = time.time()
        response = client.chat(model=self.MODEL, messages=self.history)
        _duration = time.time() - _t0
        if self._ollama_latency_pub:
            _m = Float64()
            _m.data = _duration
            self._ollama_latency_pub.publish(_m)

        payload = {
            'role': 'assistant',
            'content': response.message.content,
        }

        self.add_to_history(payload)
        clean_message = response.message.content.replace('\n', ' ').strip()
        self.to_tts(clean_message)
        self.is_generating = False

    def to_tts(self, utterance: str):
        """
        Send a utterance to the TTS node for speech synthesis.
        """
        if self.tts_publisher:
            msg = String()
            msg.data = utterance
            self.tts_publisher.publish(msg)
