const fs = require('fs');
const path = require('path');
const express = require('express');
const router = express.Router();
const db = require('../db');
const { exec, spawn } = require('child_process');
const WebSocket = require('ws');

let rosLaunchProcess = null;
let wsClients = [];
let lastGeneratedScriptPath = null; // Set when agents are saved to disk

/**
 * Start or restart the ros2 launch process.
 * Passes the last saved script path as a launch argument so the launch file
 * never needs to guess its own location in the install tree.
 */
const startOrRestartRosLaunch = () => {
    if (rosLaunchProcess) {
        console.log('Stopping existing ros2 launch process...');
        rosLaunchProcess.kill('SIGINT');
    }

    const launchArgs = ['launch', 'ros2_orchestration', 'llm.launch.py'];
    if (lastGeneratedScriptPath) {
        launchArgs.push(`script:=${lastGeneratedScriptPath}`);
        console.log(`Using generated script: ${lastGeneratedScriptPath}`);
    } else {
        console.warn('No generated script path set — launch may fail if default path is wrong');
    }

    console.log('Starting ros2 launch process...');
    rosLaunchProcess = spawn('ros2', launchArgs, {
        stdio: ['pipe', 'pipe', 'pipe'],
    });

    console.log('ros2 launch process started with PID:', rosLaunchProcess.pid);

    // Stream stdout to WebSocket clients
    rosLaunchProcess.stdout.on('data', (data) => {
        console.log(`ros2 launch stdout: ${data}`);
        wsClients.forEach((client) => {
            if (client.readyState === WebSocket.OPEN) {
                client.send(JSON.stringify({ type: 'stdout', message: data.toString() }));
            }
        });
    });

    // Stream stderr to WebSocket clients
    rosLaunchProcess.stderr.on('data', (data) => {
        console.error(`ros2 launch stderr: ${data}`);
        wsClients.forEach((client) => {
            if (client.readyState === WebSocket.OPEN) {
                client.send(JSON.stringify({ type: 'stderr', message: data.toString() }));
            }
        });
    });

    rosLaunchProcess.on('close', (code) => {
        console.log(`ros2 launch process exited with code ${code}`);
        rosLaunchProcess = null;
        wsClients.forEach((client) => {
            if (client.readyState === WebSocket.OPEN) {
                client.send(JSON.stringify({ type: 'close', message: `ros2 launch exited with code ${code}` }));
            }
        });
    });

    rosLaunchProcess.on('error', (err) => {
        console.error('Failed to start ros2 launch process:', err);
        wsClients.forEach((client) => {
            if (client.readyState === WebSocket.OPEN) {
                client.send(JSON.stringify({ type: 'error', message: 'Failed to start ros2 launch process' }));
            }
        });
    });
};

// WebSocket server for streaming ros2 launch output
const wss = new WebSocket.Server({ noServer: true });

wss.on('connection', (ws) => {
    console.log('WebSocket client connected');
    wsClients.push(ws);

    ws.on('close', () => {
        console.log('WebSocket client disconnected');
        wsClients = wsClients.filter((client) => client !== ws);
    });

    ws.on('error', (err) => {
        console.error('WebSocket error:', err);
    });
});

/**
 * Generate the imports and boilerplate code for the Python file.
 * @returns {string} - The imports and boilerplate code.
 */
const generateImports = () => `#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from tools import homeassistant
from tools import misc
from tools import robot

from ros2_orchestration.agent_interface.agent import Agent, SupervisorAgent
from ros2_orchestration.agent_interface.registry import tool_description
`;

/**
 * Generate Python code for an agent class.
 * @param {string} agentName - Name of the agent (e.g., "Light").
 * @param {Array<string>} tools - List of tools to register for the agent.
 * @returns {string} - Python code for the agent class.
 */
// Strip trailing "Agent" so "CookingAgent" → "cooking", "Light" → "light"
const agentSlug = (name) => name.replace(/Agent$/i, '').toLowerCase();

const generateAgentClass = (agentName, tools) => {
  const className = agentName.endsWith('Agent') ? agentName : `${agentName}Agent`;
  const slug = agentSlug(agentName);
  const toolsRegistration = tools
    .map((tool) => `            ${tool.source}.${tool.name}`)
    .join(',\n');

  return `
class ${className}(Agent):
    def __init__(self, model, name, node=None):
        super().__init__(model, name, node)
        self.registry.register_tools([
${toolsRegistration}
        ])

    @tool_description({
        'type': 'function',
        'function': {
            'name': 'call_${slug}_agent',
            'description': 'Forward ${slug}-related requests to the ${slug} agent. Only call this for ${slug} tasks, not for unrelated requests.',
            'parameters': {
                'type': 'object',
                'required': ['utterance'],
                'properties': {
                    'utterance': {
                        'type': 'string',
                        'description': 'The user utterance to be processed by the ${slug} agent.',
                    },
                },
            },
        },
    })
    def on_agent_call(self, utterance='Failed to send utterance to ${slug} agent.'):
        return super().on_agent_call({"data": utterance})
`;
};

/**
 * Generate the main block of the Python file.
 * @param {Array<string>} agentNames - List of agent names.
 * @returns {string} - The main block code.
 */
const generateMainBlock = (agentNames, systemPromptText = '') => {
  const agentInstances = agentNames
    .map((agentName) => {
      const cls = agentName.endsWith('Agent') ? agentName : `${agentName}Agent`;
      const slug = agentSlug(agentName);
      return `    ${slug}_agent = ${cls}('${slug}-llama3.2', '${slug}-agent', node)`;
    })
    .join('\n');

  const toolRegistrations = agentNames
    .map((agentName) => {
      const slug = agentSlug(agentName);
      return `    OllamaHandler.registry.register_tool(${slug}_agent.on_agent_call, 'call_${slug}_agent')`;
    })
    .join('\n');

  // Escape triple-quotes so the system prompt text can't break the Python heredoc
  const escapedPrompt = systemPromptText.replace(/"""/g, '\\"\\"\\"');

  return `
SYSTEM_PROMPT = """${escapedPrompt}"""

if __name__ == '__main__':
    rclpy.init()
    node = Node('llm_node')

${agentInstances}

    OllamaHandler = SupervisorAgent(model='llama3.2', name='supervisor', node=node)
    if SYSTEM_PROMPT.strip():
        OllamaHandler.add_to_history({'role': 'system', 'content': SYSTEM_PROMPT})

${toolRegistrations}

    OllamaHandler.init_subscriber()
    OllamaHandler.registry.register_tools([
        misc.speak,
    ])

    robot.init_robot(node)
    homeassistant.init_state_subscriber(node)
    node.get_logger().info('LLM node initialized')

    rclpy.spin(node)

    node.destroy_node()
    rclpy.shutdown()
`;
};

/**
 * Save the complete Python file to disk.
 * @param {Object} selectedAgents - Object where keys are agent names and values are lists of tools.
 * @param {string} outputFile - Path to the output Python file.
 */
const saveCompletePythonFile = (selectedAgents, outputFile, systemPromptText = '') => {
  const imports = generateImports();
  const agentClasses = Object.entries(selectedAgents)
    .map(([agentName, tools]) => generateAgentClass(agentName, tools))
    .join('\n');
  const mainBlock = generateMainBlock(Object.keys(selectedAgents), systemPromptText);

  const fullCode = `${imports}\n${agentClasses}\n${mainBlock}`;

  fs.writeFileSync(outputFile, fullCode, 'utf8');
};

// POST route to save the complete Python file
const ensureDirectoryExists = (dirPath) => {
    if (!fs.existsSync(dirPath)) {
        fs.mkdirSync(dirPath, { recursive: true });
    }
};

// Save agents to disk
router.post('/agents', (req, res) => {
    const { selectedAgents, outputFile, systemPromptText = '' } = req.body;

    if (!selectedAgents || !outputFile) {
        return res.status(400).json({ error: 'Missing required fields: selectedAgents or outputFile' });
    }

    try {
        const outputPath = path.resolve(__dirname, '../../../scripts/', outputFile);
        ensureDirectoryExists(path.dirname(outputPath));
        saveCompletePythonFile(selectedAgents, outputPath, systemPromptText);
        lastGeneratedScriptPath = outputPath;

        res.json({ message: 'Agents saved successfully.', filePath: outputPath });
    } catch (error) {
        console.error('Error saving agents to disk:', error);
        res.status(500).json({ error: 'Failed to save agents to disk.' });
    }
});

// Endpoint to create Ollama models for agents
router.post('/create-agent-models', async (req, res) => {
    const { selectedAgents } = req.body;

    if (!selectedAgents || Object.keys(selectedAgents).length === 0) {
        return res.status(400).json({ error: 'Selected agents are required.' });
    }

    try {
        const date = new Date().toISOString().split('T')[0];
        const modelFiles = [];

        // Iterate over each agent and create a model file
        for (const [agentName, tools] of Object.entries(selectedAgents)) {
            // Fetch the agentPrompt for the current agent from the database
            const agentPrompt = await new Promise((resolve, reject) => {
                db.get(
                    `SELECT prompt FROM Agents WHERE name = ?`,
                    [agentName],
                    (err, row) => {
                        if (err) {
                            reject(err);
                        } else {
                            resolve(row ? row.prompt : 'No prompt available for this agent.');
                        }
                    }
                );
            });

            const sanitizedAgentName = agentSlug(agentName).replace(/[^a-zA-Z0-9_-]/g, '_');
            const filename = `Modelfile-${date}-${sanitizedAgentName}`;
            const filePath = path.join(__dirname, '../../../models/agent_models', filename);

            const fileContent = `FROM llama3.2
PARAMETER temperature 0.2
PARAMETER num_ctx 128000
SYSTEM """
${agentPrompt}
"""
`;

            // Write the model file to disk
            await new Promise((resolve, reject) => {
                fs.writeFile(filePath, fileContent.trim(), (err) => {
                    if (err) {
                        console.error(`Error writing file for agent ${agentName}:`, err);
                        reject(err);
                    } else {
                        console.log(`Model file written for agent ${agentName} at ${filePath}`);
                        resolve();
                    }
                });
            });

            // Prepare the CLI command
            const command = `ollama create ${sanitizedAgentName}-llama3.2 -f ${filePath}`;  // sanitizedAgentName already uses agentSlug
            console.log(`Executing command for agent ${agentName}:`, command);

            // Execute the CLI command
            await new Promise((resolve, reject) => {
                exec(command, (error, stdout, stderr) => {
                    if (error) {
                        console.error(`Error executing CLI command for agent ${agentName}:`, stderr);
                        reject(stderr);
                    } else {
                        console.log(`CLI command output for agent ${agentName}:`, stdout);
                        resolve();
                    }
                });
            });

            // Add the command and file path to the response
            modelFiles.push({ agentName, filePath, command });
        }

        res.json({
            message: 'Ollama models successfully created for all agents.',
            modelFiles,
        });
    } catch (error) {
        console.error('Error creating Ollama models:', error);
        res.status(500).json({ error: 'Failed to create Ollama models.', details: error });
    }
});

// Save system prompt to disk
router.post('/system-prompt', (req, res) => {
    const { selectedPrompt } = req.body;

    if (!selectedPrompt || !selectedPrompt.name || !selectedPrompt.prompt) {
        return res.status(400).json({ error: 'Selected prompt is required with a name and prompt text.' });
    }

    try {
        const date = new Date().toISOString().split('T')[0];
        const sanitizedPromptName = selectedPrompt.name.replace(/[^a-zA-Z0-9_-]/g, '_');
        const filename = `SystemPrompt-${date}-${sanitizedPromptName}.txt`;
        const filePath = path.join(__dirname, '../../../models/system_prompts', filename);

        const fileContent = `FROM llama3.2
PARAMETER temperature 0.2
PARAMETER num_ctx 128000
SYSTEM """
${selectedPrompt.prompt}
"""
`;

        fs.writeFileSync(filePath, fileContent.trim());
        res.json({ message: 'System prompt saved successfully.', filePath });
    } catch (error) {
        console.error('Error saving system prompt to disk:', error);
        res.status(500).json({ error: 'Failed to save system prompt to disk.' });
    }
});


// Start or restart ros2 launch
router.post('/roslaunch', (req, res) => {
    try {
        console.log('Received request to start or restart ros2 launch');
        startOrRestartRosLaunch();
        res.json({ message: 'ros2 launch started or restarted successfully.' });
    } catch (error) {
        console.error('Error starting or restarting ros2 launch:', error);
        res.status(500).json({ error: 'Failed to start or restart ros2 launch.' });
    }
});

/**
 * Generate Python code for a tool.
 * @param {Object} tool - The tool object.
 * @returns {string} - Python code for the tool.
 */
const generateToolCode = (tool) => {
    if (!tool.code) {
        console.warn(`Tool "${tool.name}" does not have a prompt. Skipping.`);
        return '';
    }
    return tool.code; // Use the tool's prompt directly
};

/**
 * Save tools to Python files based on their source.
 * @param {Array<Object>} tools - List of tools to save.
 * @param {string} outputDir - Directory to save the generated Python files.
 */
const saveToolsToPythonFiles = (tools, outputDir) => {
    const templateDir = path.resolve(__dirname, '../python_templates');
    console.log('Template directory:', templateDir);
    console.log('Tools:', tools);
    // Group tools by their source
    const toolsBySource = tools.reduce((groups, tool) => {
        const source = tool.source || 'unknown_source';
        if (!groups[source]) groups[source] = [];
        groups[source].push(tool);
        return groups;
    }, {});
    console.log('Tools grouped by source:', toolsBySource);
    // Process each source
    Object.entries(toolsBySource).forEach(([source, tools]) => {
        const templateFilePath = path.join(templateDir, `${source}.py`);
        const outputFilePath = path.join(outputDir, `${source}.py`);
        console.log('Output file path:', outputFilePath);
        console.log('Template file path:', templateFilePath);
        // Read the template file
        let templateContent = '';
        if (fs.existsSync(templateFilePath)) {
            templateContent = fs.readFileSync(templateFilePath, 'utf8');
        } else {
            console.warn(`Template file for source "${source}" not found. Using an empty template.`);
        }

        // Generate code for the tools
        const toolsCode = tools.map((tool) => generateToolCode(tool)).join('\n');

        // Combine the template and tools code
        const finalContent = `${templateContent}\n\n# Generated Tools\n${toolsCode.replace(/\/\//, '#')}`;

        // Ensure the output directory exists
        ensureDirectoryExists(outputDir);

        // Write the final content to the output file
        fs.writeFileSync(outputFilePath, finalContent, 'utf8');
        console.log(`Tools for source "${source}" saved to ${outputFilePath}`);
    });
};

// POST route to save tools to Python files
router.post('/tools', (req, res) => {
    const { tools, outputDir } = req.body;

    if (!tools || !outputDir) {
        return res.status(400).json({ error: 'Missing required fields: tools or outputDir' });
    }

    try {
        const resolvedOutputDir = path.resolve(__dirname, '../../../scripts', outputDir);
        saveToolsToPythonFiles(tools, resolvedOutputDir);

        res.json({ message: 'Tools saved successfully.', outputDir: resolvedOutputDir });
    } catch (error) {
        console.error('Error saving tools to Python files:', error);
        res.status(500).json({ error: 'Failed to save tools to Python files.' });
    }
});

module.exports = {
    saveRoutes: router, // Ensure this is exported correctly
    wss, // WebSocket server
};
