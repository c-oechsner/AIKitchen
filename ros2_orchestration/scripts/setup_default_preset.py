#!/usr/bin/env python3
"""
Generate generated_agents.py from the 'DefaultPreset' DB entry.

Run before starting the llm-node to ensure a working configuration exists
even when the web frontend has never been used to save one.

Usage:
    python3 src/ros2_orchestration/scripts/setup_default_preset.py
"""

import os
import sqlite3
import subprocess
import sys
import textwrap

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'frontend-project', 'backend', 'kitchenDB.db')
OUT_PATH = os.path.join(os.path.dirname(__file__), 'generated_agents.py')
PRESET_NAME = 'DefaultPreset'
BASE_MODEL = 'llama3.2'


def query_preset(cur):
    cur.execute(
        '''SELECT p.id, sp.prompt
           FROM Presets p
           LEFT JOIN SystemPrompt sp ON p.system_prompt_id = sp.id
           WHERE p.name = ?''',
        (PRESET_NAME,)
    )
    row = cur.fetchone()
    if not row:
        print(f'[setup] Preset "{PRESET_NAME}" not found in DB — skipping generation.')
        sys.exit(0)
    return row  # (preset_id, system_prompt_text)


def query_agents(cur, preset_id):
    cur.execute(
        '''SELECT a.name, a.prompt
           FROM Agents a
           JOIN PresetAgents pa ON a.id = pa.agent_id
           WHERE pa.preset_id = ?''',
        (preset_id,)
    )
    return cur.fetchall()  # [(agent_name, agent_prompt), ...]


def query_tools(cur, agent_name):
    cur.execute(
        '''SELECT t.name
           FROM Tools t
           JOIN AgentSelectedTools ast ON t.id = ast.tool_id
           JOIN Agents a ON ast.agent_id = a.id
           WHERE a.name = ?''',
        (agent_name,)
    )
    return [r[0] for r in cur.fetchall()]


def create_ollama_model(agent_name, agent_prompt):
    sanitized = agent_name.lower().replace(' ', '_')
    model_name = f'{sanitized}-{BASE_MODEL}'
    models_dir = os.path.join(os.path.dirname(__file__), '..', 'models', 'agent_models')
    os.makedirs(models_dir, exist_ok=True)
    mf_path = os.path.join(models_dir, f'Modelfile-default-{sanitized}')
    with open(mf_path, 'w') as f:
        f.write(f'FROM {BASE_MODEL}\nPARAMETER temperature 0.2\nPARAMETER num_ctx 128000\nSYSTEM """\n{agent_prompt}\n"""\n')
    result = subprocess.run(['ollama', 'create', model_name, '-f', mf_path],
                            capture_output=True, text=True)
    if result.returncode != 0:
        print(f'[setup] Warning: ollama create for {model_name} failed: {result.stderr.strip()}')
    else:
        print(f'[setup] Model ready: {model_name}')
    return model_name


def tool_source(tool_name):
    homeassistant_tools = {
        'toggle_light', 'adjust_brightness', 'adjust_color',
        'toggle_oven', 'toggle_coffee_machine', 'make_espresso',
    }
    robot_tools = {'place_cup_to_coffee_machine'}
    if tool_name in homeassistant_tools:
        return 'homeassistant'
    if tool_name in robot_tools:
        return 'robot'
    return 'misc'


def _agent_slug(name):
    """Strip trailing 'Agent' suffix: 'CookingAgent' → 'cooking', 'Light' → 'light'."""
    if name.lower().endswith('agent'):
        return name[:-5].lower()
    return name.lower()


def generate_agent_class(agent_name, tools):
    class_name = agent_name if agent_name.endswith('Agent') else agent_name[0].upper() + agent_name[1:] + 'Agent'
    tool_lines = []
    for t in tools:
        src = tool_source(t)
        tool_lines.append(f'            {src}.{t},')
    tool_block = '\n'.join(tool_lines) if tool_lines else '            # no tools configured'

    desc_name = _agent_slug(agent_name)
    return f'''\
class {class_name}(Agent):
    def __init__(self, model, name, node=None):
        super().__init__(model, name, node)
        self.registry.register_tools([
{tool_block}
        ])

    @tool_description({{
        'type': 'function',
        'function': {{
            'name': 'call_{desc_name}_agent',
            'description': 'Forward {desc_name}-related requests to the {desc_name} agent. Only call this for {desc_name} tasks, not for unrelated requests.',
            'parameters': {{
                'type': 'object',
                'required': ['utterance'],
                'properties': {{
                    'utterance': {{
                        'type': 'string',
                        'description': 'The user utterance to be processed by the {desc_name} agent.',
                    }},
                }},
            }},
        }},
    }})
    def on_agent_call(self, utterance='Failed to send utterance to {desc_name} agent.'):
        return super().on_agent_call({{"data": utterance}})
'''


def generate_script(system_prompt, agents):
    agent_names = [a[0] for a in agents]

    agent_classes = '\n'.join(generate_agent_class(n, []) for n in agent_names)

    def _class(n):
        return n if n.endswith('Agent') else n[0].upper() + n[1:] + 'Agent'

    agent_instances = '\n'.join(
        f"    {_agent_slug(n)}_agent = {_class(n)}('{_agent_slug(n)}-{BASE_MODEL}', '{_agent_slug(n)}-agent', node)"
        for n in agent_names
    )
    tool_regs = '\n'.join(
        f"    OllamaHandler.registry.register_tool({_agent_slug(n)}_agent.on_agent_call, 'call_{_agent_slug(n)}_agent')"
        for n in agent_names
    )

    escaped_prompt = (system_prompt or '').replace('"""', '\\"\\"\\"')

    return f'''\
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from tools import homeassistant
from tools import misc
from tools import robot

from ros2_orchestration.agent_interface.agent import Agent, SupervisorAgent
from ros2_orchestration.agent_interface.registry import tool_description

{agent_classes}

SYSTEM_PROMPT = """{escaped_prompt}"""

if __name__ == '__main__':
    rclpy.init()
    node = Node('llm_node')

{agent_instances}

    OllamaHandler = SupervisorAgent(model='{BASE_MODEL}', name='supervisor', node=node)
    if SYSTEM_PROMPT.strip():
        OllamaHandler.add_to_history({{'role': 'system', 'content': SYSTEM_PROMPT}})

{tool_regs}

    OllamaHandler.init_subscriber()
    OllamaHandler.registry.register_tools([
        homeassistant.toggle_oven,
        misc.speak,
    ])

    robot.init_robot(node)
    homeassistant.init_state_subscriber(node)
    node.get_logger().info('LLM node initialized')

    rclpy.spin(node)

    node.destroy_node()
    rclpy.shutdown()
'''


def wait_for_ollama():
    import time
    print('[setup] Waiting for Ollama to be ready...')
    for _ in range(30):
        r = subprocess.run(['ollama', 'list'], capture_output=True)
        if r.returncode == 0:
            print('[setup] Ollama is ready.')
            return True
        time.sleep(2)
    print('[setup] Warning: Ollama did not become ready in time.')
    return False


def pull_base_model():
    print(f'[setup] Ensuring base model {BASE_MODEL} is available...')
    result = subprocess.run(['ollama', 'pull', BASE_MODEL], capture_output=True, text=True)
    if result.returncode != 0:
        print(f'[setup] Warning: ollama pull {BASE_MODEL} failed: {result.stderr.strip()}')
    else:
        print(f'[setup] Base model {BASE_MODEL} ready.')


def main():
    db = sqlite3.connect(os.path.abspath(DB_PATH))
    cur = db.cursor()

    preset_id, system_prompt = query_preset(cur)
    agents = query_agents(cur, preset_id)
    db.close()

    print(f'[setup] DefaultPreset: {len(agents)} agent(s), prompt: "{(system_prompt or "")[:60]}..."')

    wait_for_ollama()
    pull_base_model()

    for agent_name, agent_prompt in agents:
        create_ollama_model(agent_name, agent_prompt)

    # Only write if the file does not already exist (don't overwrite frontend-configured scripts)
    if os.path.exists(OUT_PATH):
        print(f'[setup] {OUT_PATH} already exists — skipping generation (frontend config takes priority).')
    else:
        script = generate_script(system_prompt, agents)
        with open(OUT_PATH, 'w') as f:
            f.write(script)
        print(f'[setup] Generated {OUT_PATH} from DefaultPreset.')


if __name__ == '__main__':
    main()
