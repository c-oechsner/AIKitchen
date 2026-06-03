import React, { useState, useEffect } from 'react';
import { saveTool, fetchToolById, fetchAllTools, updateTool, deleteTool } from '../../services/api';
import Editor from 'react-simple-code-editor';
import Prism from 'prismjs';
import 'prismjs/components/prism-python';
import 'prism-themes/themes/prism-vs.css';

// Boilerplate code for different sources
const getBoilerplateCode = (toolName, source) => {
    if (source === 'homeassistant') {
        return `@tool_description({
    'type': 'function',
    'function': {
        'name': '${toolName}',
        'description': '<Describe the functionality of the tool here.>',
        'parameters': {
            'type': 'object',
            'required': [],
            'properties': {},
        },
    },
})
def ${toolName}():
    """
    <Describe what this tool does.>
    Args:
    Return:
        str: <A string describing the result of the tool's action.>
    """
    # Add your implementation here
    homeassistant_publisher.publish(json.dumps({
        "action": 'turn_on',
        "entity_id": "<entity_id>",
    }))
    success_message = "<success_message>"
    failure_message = "<failure_message>"
    timeout_message = "<timeout_message>"
    return wait_for_homeassistant_response(success_message, failure_message, timeout_message, timeout=30)
`;
    }
    // Add more boilerplate templates for other sources as needed
    else if (source === 'robot') {
        return `@tool_description({
    'type': 'function',
    'function': {
        'name': '${toolName}',
        'description': '<Describe the functionality of the tool here.>',
        'parameters': {
            'type': 'object',
            'required': [],
            'properties': {},
        },
    },
})
def ${toolName}():
    """
    <Describe what this tool does.>
    Args:
    Return:
        str: <A string describing the result of the tool's action.>
    """
    # Add your implementation here
    response = waitForRobotMovement('<position>')
    if not response:
        return ERROR_MSG
    return "SUCCESS_MSG"
`;
    }
    return `@tool_description({
    'type': 'function',
    'function': {
        'name': '${toolName}',
        'description': 'Describe the functionality of the tool here.',
        'parameters': {
            'type': 'object',
            'required': [],
            'properties': {},
        },
    },
})
def ${toolName}():
    """
    Describe what this tool does.
    Args:
    Return:
        str: A string describing the result of the tool's action.
    """
    # Add your implementation here
    return <message to main agent>
`;
};

export const ToolCreator = ({ onToolSaved }) => {
    const [toolId, setToolId] = useState(null); // Store the selected tool's ID
    const [toolName, setToolName] = useState('');
    const [tools, setTools] = useState([]);
    const [code, setCode] = useState('');
    const [source, setSource] = useState(''); // Selected source
    const [sources, setSources] = useState([]); // List of unique sources
    const [newSource, setNewSource] = useState(''); // Temporary new source
    const [error, setError] = useState(null);
    const [isCreatingNewTool, setIsCreatingNewTool] = useState(false); // Track if creating a new tool
    const [newToolName, setNewToolName] = useState(''); // Temporary name for new tool

    // Fetch all tools and unique sources for the dropdown on component mount
    useEffect(() => {
        const loadToolsAndSources = async () => {
            try {
                const toolsData = await fetchAllTools();
                setTools(toolsData);

                // Extract unique sources from tools
                const uniqueSources = [...new Set(toolsData.map((tool) => tool.source))];
                setSources(uniqueSources);
            } catch (err) {
                console.error('Error fetching tools or sources:', err);
            }
        };

        loadToolsAndSources();
    }, []);

    // Handle tool selection
    const handleToolSelection = async (id) => {
        setIsCreatingNewTool(false); // Close "Create New Tool" mode
        setToolId(id); // Set the selected tool's ID
        setError(null);

        if (id) {
            try {
                const tool = await fetchToolById(id); // Fetch tool by ID
                if (tool) {
                    setToolName(tool.name);
                    setCode(tool.code);
                    setSource(tool.source || 'generated');
                }
            } catch (err) {
                console.error('Error fetching tool:', err);
                setError('Failed to fetch tool. Please try again.');
            }
        } else {
            // Reset fields if no tool is selected
            setToolName('');
            setCode('');
            setSource('');
        }
    };

    // Handle "Create New Tool" button click
    const handleCreateNewTool = () => {
        setIsCreatingNewTool(true);
        setToolId(null);
        setToolName('');
        setCode('');
        setSource('');
    };

    // Handle "Continue" in the popup for creating a new tool
    const handleNewToolContinue = () => {
        if (!newToolName || (!source && !newSource)) {
            setError('Tool name and source are required.');
            return;
        }

        const selectedSource = newSource || source; // Use new source if provided
        setSource(selectedSource);
        setToolName(newToolName);
        setCode(getBoilerplateCode(newToolName, selectedSource)); // Generate boilerplate code
        setIsCreatingNewTool(false); // Close the popup
        setNewToolName(''); // Reset the temporary name
        setNewSource(''); // Reset the temporary source
        setError(null); // Clear any errors
    };

    const handleSave = async () => {
        if (!toolName || !code || !source) {
            setError('Tool name, source, and code are required.');
            return;
        }

        try {
            if (toolId) {
                // Update an existing tool
                const updatedTool = { name: toolName, code, source };
                await updateTool(toolId, updatedTool);
            } else {
                // Create a new tool
                const newTool = { name: toolName, code, source };
                await saveTool(newTool);
            }

            onToolSaved(); // Notify parent to refresh tools
            setToolId(null);
            setToolName('');
            setCode('');
            setSource('');
            setError(null);

            // Refresh the list of tools and sources after saving
            const toolsData = await fetchAllTools();
            setTools(toolsData);
            const uniqueSources = [...new Set(toolsData.map((tool) => tool.source))];
            setSources(uniqueSources);
        } catch (err) {
            console.error('Error saving tool:', err);
            setError('Failed to save the tool. Please try again.');
        }
    };

    const handleDelete = async () => {
        if (!toolId) {
            setError('No tool selected to delete.');
            return;
        }

        const confirmDelete = window.confirm('Are you sure you want to delete this tool?');
        if (!confirmDelete) return;

        try {
            await deleteTool(toolId); // Delete the tool via API
            setToolId(null);
            setToolName('');
            setCode('');
            setSource('');
            setError(null);

            // Refresh the list of tools and sources after deletion
            const toolsData = await fetchAllTools();
            setTools(toolsData);
            const uniqueSources = [...new Set(toolsData.map((tool) => tool.source))];
            setSources(uniqueSources);

            onToolSaved(); // Notify parent to refresh tools if needed
        } catch (err) {
            console.error('Error deleting tool:', err);
            setError('Failed to delete the tool. Please try again.');
        }
    };

    return (
        <div className="p-4 border rounded shadow">
            <h2 className="text-xl font-bold mb-4">Create or Edit Tool</h2>
            {error && <div className="text-red-500 mb-4">{error}</div>}
            <div className="mb-4 flex items-center gap-4">
                    <select
                        value={toolId || ''}
                        onChange={(e) => handleToolSelection(e.target.value || null)}
                        className="w-full p-2 border rounded flex-1"
                    >
                        <option value="">-- Select Tool --</option>
                        {tools.map((tool) => (
                            <option key={tool.id} value={tool.id}>
                                {tool.name}
                            </option>
                        ))}
                    </select>
                <button
                    onClick={handleDelete}
                    className="bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600 transition"
                    disabled={!toolId}
                >
                    Delete Tool
                </button>
                <button
                    onClick={handleCreateNewTool}
                    className="bg-green-500 text-white px-4 py-2 rounded hover:bg-green-600 transition"
                >
                    Create New Tool
                </button>
            </div>

            {/* Popup for creating a new tool */}
            {isCreatingNewTool && (
                <div className="mb-4">
                    <label className="block font-bold mb-2">New Tool Name</label>
                    <input
                        type="text"
                        value={newToolName}
                        onChange={(e) => setNewToolName(e.target.value)}
                        className="w-full p-2 border rounded"
                        placeholder="Enter new tool name"
                    />
                    <label className="block font-bold mb-2 mt-4">Select or Create Source</label>
                    <select
                        value={source || ''}
                        onChange={(e) => setSource(e.target.value)}
                        className="w-full p-2 border rounded"
                    >
                        <option value="">-- Select Source --</option>
                        {sources.map((src, index) => (
                            <option key={index} value={src}>
                                {src}
                            </option>
                        ))}
                        <option value="new">-- Create New Source --</option>
                    </select>
                    {source === 'new' && (
                        <input
                            type="text"
                            value={newSource}
                            onChange={(e) => setNewSource(e.target.value)}
                            className="w-full p-2 border rounded mt-2"
                            placeholder="Enter new source"
                        />
                    )}
                    <button
                        onClick={handleNewToolContinue}
                        className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 transition mt-4"
                    >
                        Continue
                    </button>
                </div>
            )}

            {/* Show the fields only if a tool is selected or creating a new tool */}
            {(toolId || (!isCreatingNewTool && toolName)) && (
                <>
                    <div className="mb-4">
                        <label className="block font-bold mb-2">Tool Name</label>
                        <input
                            type="text"
                            value={toolName}
                            disabled
                            onChange={(e) => setToolName(e.target.value)}
                            className="w-full p-2 border rounded"
                            placeholder="Enter tool name"
                        />
                    </div>
                    <div className="mb-4">
                        <label className="block font-bold mb-2">Source</label>
                        <input
                            type="text"
                            value={source}
                            disabled
                            onChange={(e) => setSource(e.target.value)}
                            className="w-full p-2 border rounded"
                            placeholder="Enter source"
                        />
                    </div>
                    <div className="mb-4">
                        <label className="block font-bold mb-2">Code</label>
                        <Editor
                            value={code}
                            onValueChange={(newCode) => setCode(newCode)}
                            highlight={(code) => Prism.highlight(code, Prism.languages.python, 'python')}
                            padding={10}
                            className="border rounded bg-gray-100 font-mono text-sm"
                            style={{
                                minHeight: '150px',
                                fontFamily: '"Fira code", "Fira Mono", monospace',
                                fontSize: 14,
                            }}
                        />
                    </div>
                    <button
                        onClick={handleSave}
                        className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 transition"
                        disabled={!toolName || !code || !source}
                    >
                        Save Tool
                    </button>
                </>
            )}
        </div>
    );
};
