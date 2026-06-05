import { BASE_API_URL } from '../constants.js';
const API_BASE_URL = `${BASE_API_URL}/api`;

//
// Agents API
//

// Fetch all agents with their tools
export const fetchAgents = async () => {
    const response = await fetch(`${API_BASE_URL}/agents`);
    if (!response.ok) {
        throw new Error('Failed to fetch agents');
    }
    return response.json();
};

// Fetch a single agent with its tools
export const fetchAgentById = async (agentId) => {
    const response = await fetch(`${API_BASE_URL}/agents/${agentId}`);
    if (!response.ok) {
        throw new Error('Failed to fetch agent');
    }
    return response.json();
};

// Add a new agent
export const addAgent = async (agent) => {
    const response = await fetch(`${API_BASE_URL}/agents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(agent),
    });
    if (!response.ok) {
        throw new Error('Failed to add agent');
    }
    return response.json();
};

// Delete an agent by ID
export const deleteAgent = async (agentId) => {
    const response = await fetch(`${API_BASE_URL}/agents/${agentId}`, {
        method: 'DELETE',
    });
    if (!response.ok) {
        throw new Error('Failed to delete agent');
    }
    return response.json();
};
// Update an existing agent
export const updateAgent = async (agentId, updatedAgent) => {
    const response = await fetch(`${API_BASE_URL}/agents/${agentId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updatedAgent),
    });
    if (!response.ok) {
        throw new Error('Failed to update agent');
    }
    return response.json();
};

// Update tool selection for an agent
export const updateToolSelection = async (agentId, toolId, isSelected) => {
    const response = await fetch(`${API_BASE_URL}/agents/${agentId}/tools/selection`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tool_id: toolId, is_selected: isSelected }),
    });
    if (!response.ok) {
        throw new Error('Failed to update tool selection');
    }
    return response.json();
};

//
// System Prompts API
//

// Fetch all system prompts
export const fetchSystemPrompts = async () => {
    const response = await fetch(`${API_BASE_URL}/system-prompts`);
    if (!response.ok) {
        throw new Error('Failed to fetch system prompts');
    }
    return response.json();
};

// Fetch a single system prompt by ID
export const fetchSystemPromptById = async (promptId) => {
    const response = await fetch(`${API_BASE_URL}/system-prompts/${promptId}`);
    if (!response.ok) {
        throw new Error('Failed to fetch system prompt');
    }
    return response.json();
};

// Add a new system prompt
export const addSystemPrompt = async (systemPrompt) => {
    const response = await fetch(`${API_BASE_URL}/system-prompts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(systemPrompt),
    });
    if (!response.ok) {
        throw new Error('Failed to add system prompt');
    }
    return response.json();
};

// Update an existing system prompt
export const updateSystemPrompt = async (promptId, updatedPrompt) => {
    const response = await fetch(`${API_BASE_URL}/system-prompts/${promptId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updatedPrompt),
    });
    if (!response.ok) {
        throw new Error('Failed to update system prompt');
    }
    return response.json();
};

// Delete a system prompt by ID
export const deleteSystemPrompt = async (promptId) => {
    const response = await fetch(`${API_BASE_URL}/system-prompts/${promptId}`, {
        method: 'DELETE',
    });
    if (!response.ok) {
        throw new Error('Failed to delete system prompt');
    }
    return response.json();
};

//
// Presets API
//

// Fetch all presets
export const fetchPresets = async () => {
    const response = await fetch(`${API_BASE_URL}/presets`);
    if (!response.ok) {
        throw new Error('Failed to fetch presets');
    }
    return response.json();
};

// Fetch a single preset by ID
export const fetchPresetById = async (presetId) => {
    const response = await fetch(`${API_BASE_URL}/presets/${presetId}`);
    if (!response.ok) {
        throw new Error('Failed to fetch preset');
    }
    return response.json();
};

// Add a new preset
export const addPreset = async (preset) => {
    const response = await fetch(`${API_BASE_URL}/presets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(preset),
    });
    if (!response.ok) {
        throw new Error('Failed to add preset');
    }
    return response.json();
};

// Update an existing preset
export const updatePreset = async (presetId, updatedPreset) => {
    const response = await fetch(`${API_BASE_URL}/presets/${presetId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updatedPreset),
    });
    if (!response.ok) {
        throw new Error('Failed to update preset');
    }
    return response.json();
};

// Delete a preset by ID
export const deletePreset = async (presetId) => {
    const response = await fetch(`${API_BASE_URL}/presets/${presetId}`, {
        method: 'DELETE',
    });
    if (!response.ok) {
        throw new Error('Failed to delete preset');
    }
    return response.json();
};

// Update agents for a preset
export const updatePresetAgents = async (presetId, agents) => {
    const response = await fetch(`${API_BASE_URL}/presets/${presetId}/agents`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agents }),
    });
    if (!response.ok) {
        throw new Error('Failed to update preset agents');
    }
    return response.json();
};

//
// Tools API
//

// Fetch all tools
export const fetchAllTools = async () => {
    const response = await fetch(`${API_BASE_URL}/tools`);
    if (!response.ok) {
        throw new Error('Failed to fetch tools');
    }
    return response.json();
};

// Fetch a single tool by ID
export const fetchToolById = async (toolId) => {
    const response = await fetch(`${API_BASE_URL}/tools/${toolId}`);
    if (!response.ok) {
        throw new Error('Failed to fetch tool');
    }
    return response.json();
};
export const fetchToolByName = async (name) => {
    const response = await fetch(`${API_BASE_URL}/tools/${name}`);
    if (!response.ok) {
        return null; // Return null if the tool doesn't exist
    }
    return response.json();
};

// Add a new tool
export const addTool = async (tool) => {
    const response = await fetch(`${API_BASE_URL}/tools`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(tool),
    });
    if (!response.ok) {
        throw new Error('Failed to add tool');
    }
    return response.json();
};

// Update an existing tool
export const updateTool = async (toolId, updatedTool) => {
    const response = await fetch(`${API_BASE_URL}/tools/${toolId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updatedTool),
    });
    if (!response.ok) {
        throw new Error('Failed to update tool');
    }
    return response.json();
};

export const saveTool = async (tool) => {
    const response = await fetch(`${API_BASE_URL}/tools`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(tool),
    });

    if (!response.ok) {
        throw new Error('Failed to save tool');
    }

    return response.json();
};

// Delete a tool by ID
export const deleteTool = async (toolId) => {
    const response = await fetch(`${API_BASE_URL}/tools/${toolId}`, {
        method: 'DELETE',
    });
    if (!response.ok) {
        throw new Error('Failed to delete tool');
    }
    return response.json();
};

//
// Save to Disk API
//

// Save agents to disk
export const saveAgentsToDisk = async (selectedAgents, outputFile, systemPromptText = '') => {
    console.log('Saving agents to disk:', { selectedAgents, outputFile }); // Debug log

    const response = await fetch(`${API_BASE_URL}/save-to-disk/agents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ selectedAgents, outputFile, systemPromptText }),
    });

    if (!response.ok) {
        throw new Error('Failed to save agents to disk');
    }

    return response.json();
};

// Save a system prompt to disk
export const saveSystemPromptToDisk = async (selectedPrompt) => {
    const response = await fetch(`${API_BASE_URL}/save-to-disk/system-prompt`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ selectedPrompt }),
    });
    if (!response.ok) {
        throw new Error('Failed to save system prompt to disk');
    }
    return response.json();
};

export const restartRoslaunch = async () => {
    const response = await fetch(`${API_BASE_URL}/save-to-disk/roslaunch`, {
        method: 'POST',
    });

    if (!response.ok) {
        throw new Error('Failed to start or restart roslaunch');
    }

    return response.json();
};

// Create Ollama models for agents
export const createAgentModels = async (selectedAgents) => {
    const response = await fetch(`${API_BASE_URL}/save-to-disk/create-agent-models`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ selectedAgents }),
    });
    if (!response.ok) {
        throw new Error('Failed to create Ollama agent models');
    }
    return response.json();
};

// Save tools to Python files
export const saveToolsToDisk = async (tools, outputDir) => {
    const response = await fetch(`${API_BASE_URL}/save-to-disk/tools`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tools, outputDir }),
    });

    if (!response.ok) {
        throw new Error('Failed to save tools to disk');
    }

    return response.json();
};
