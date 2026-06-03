# ros2_orchestration

Node for Agent Orchestration

## Idea

User <-> World <-> System

## Components

* Observer: receives status updates from the environment and system (tool-agents), processes it and forwards information & request to Manager
* Manager: Receives request from observer and then distributes tasks to sub-agents
* (Planner): In case manager figures out the user request is complex, planner does further planning and gives the plan ack to the manager

## Entrypoints

* `ros2 run ros2_orchestration observer`

## Planned Architecture

![Envisioned Architecture](https://leusmann.io/api/media/file/ros2_orchestration.png)
