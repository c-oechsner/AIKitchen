#!/bin/bash

# port conventions
# ELMO frontend 3000
# Robo frontend 3001
# AI frontend 3002
# AI backend 5000
# homeassistant 8123 (default)
# mongoDB 27017

## AIKitchen Startup Sequence
SNAME="AIKitchen"

## Load credentials from .env (never committed — copy llm_startup.env.example to .env and fill in)
ENV_FILE="$(dirname "$0")/.env"
if [ -f "$ENV_FILE" ]; then
    set -a && source "$ENV_FILE" && set +a
else
    echo "WARNING: $ENV_FILE not found. Copy llm_startup.env.example to .env and set HASS_URL and HASS_TOKEN."
fi

export LLM_WS="$HOME/llm_ws"
# Rosbridge

#tmux rename-window -t LMURoboKitchen rosbridge
#tmux send-keys -t LMURoboKitchen 'ros2 launch rosbridge_server rosbridge_websocket_launch.xml delay_between_messages:=0.0' C-m

# ollama — start server, then run setup script to ensure base model + DefaultPreset config exist
tmux new -s $SNAME -n ollama -d
tmux send-keys -t $SNAME 'ollama serve' C-m

# homeassistant
tmux new-window -t $SNAME -n homeassistant
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME 'export HASS_URL=${HASS_URL}' C-m
tmux send-keys -t $SNAME 'export TOKEN=${HASS_TOKEN}' C-m
tmux send-keys -t $SNAME 'ros2 launch ros2_homeassistant homeassistant.launch.py' C-m

# mic node (auto-restart loop — PyAudio stream can silently die)
tmux new-window -t $SNAME -n mic
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME 'while true; do ros2 run mic_node audio_pub_node; echo "[mic] node exited, restarting in 2s..."; sleep 2; done' C-m

# transcription
tmux new-window -t $SNAME -n transcription
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME 'ros2 run transcription_node transcription_node' C-m

# tts
tmux new-window -t $SNAME -n tts
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME 'ros2 launch tts_node tts_node.launch.py' C-m

# manager
tmux new-window -t $SNAME -n ix-manager
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME "ros2 launch ros2_interaction_manager interaction_manager.launch.py" C-m

# orchestration
tmux new-window -t $SNAME -n orchestrator
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME "ros2 launch ros2_orchestration orchestration.launch.py" C-m

# rosbridge
tmux new-window -t $SNAME -n rosbridge
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME "ros2 launch rosbridge_server rosbridge_websocket_launch.xml delay_between_messages:=0.0" C-m

# web backend
tmux new-window -t $SNAME -n web-backend
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME "cd ~/llm_ws/src/ros2_orchestration/frontend-project/backend" C-m
tmux send-keys -t $SNAME "node server.js --port 5000 --ip 0.0.0.0" C-m

# web frontend
tmux new-window -t $SNAME -n web-frontend
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME "PORT=3002 npm start --prefix ~/llm_ws/src/ros2_orchestration/frontend-project" C-m

# llm node — run setup script first (ensures Ollama ready + DefaultPreset script exists),
#            then launch. Use "Run" in the web frontend to reload after config changes.
tmux new-window -t $SNAME -n llm-node
tmux send-keys -t $SNAME 'source ${LLM_WS}/install/setup.bash' C-m
tmux send-keys -t $SNAME "python3 ${LLM_WS}/src/ros2_orchestration/scripts/setup_default_preset.py" C-m
tmux send-keys -t $SNAME "ros2 launch ros2_orchestration llm.launch.py script:=${LLM_WS}/src/ros2_orchestration/scripts/generated_agents.py" C-m


echo "AIKitchen Startup DONE. kill session with: tmux kill-session -t ${SNAME}"
