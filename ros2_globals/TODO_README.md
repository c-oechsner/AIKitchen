TODOs:
- add ros2_custom_messages and ros2_global to your dependencies and use the packages to create your message and services types and global routes (see common/topics.py)
- Add API to every actuator/sensor
    Proposal:
        - if api just requires the one actuator, put it into the same node into a second folder /api
        - if api requires multiple actuators (i assume e.g. robot + elmo), create new api package
    This api translates tool_calls into actually actuating movement

Information:
- ros2_orchestrator is our new LLM node, see attached picture for logic, and listen to thomas and me the next time we meet
- Important: we need the current status of ALL actuators and sensors on the topic /environment/update
