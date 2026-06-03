import React, { useState } from 'react';

export const AgentCreator = ({
    agents,
    allTools,
    handleSaveAgent,
    handleDeleteAgent,
    handleToolSelection,
    onAgentSaved,
}) => {
    const [agentId, setAgentId] = useState(null); // Selected agent ID
    const [agentName, setAgentName] = useState('');
    const [agentPrompt, setAgentPrompt] = useState('');
    const [selectedTools, setSelectedTools] = useState([]); // Tools selected for the agent
    const [error, setError] = useState(null);

    // Handle agent selection
    const handleAgentSelection = (id) => {
        const parsedId = id ? parseInt(id, 10) : null; // Ensure the ID is a number
        setAgentId(parsedId); // Set the selected agent's ID
        setError(null);

        if (parsedId) {
            const selectedAgent = agents.find((agent) => agent.id === parsedId);
            if (selectedAgent) {
                setAgentName(selectedAgent.name);
                setAgentPrompt(selectedAgent.prompt || ''); // Ensure the prompt is set, even if empty

                // Map selected tools by their IDs
                const selectedToolIds = selectedAgent.selectedTools.map((tool) => tool.id);
                setSelectedTools(selectedToolIds);
            }
        } else {
            // Reset fields if no agent is selected
            setAgentName('');
            setAgentPrompt('');
            setSelectedTools([]);
        }
    };

    // Handle saving the agent (create or update)
    const handleSave = async () => {
        if (!agentName || !agentPrompt) {
            setError('Agent name and prompt are required.');
            return;
        }

        try {
            await handleSaveAgent(agentId, agentName, agentPrompt, selectedTools);

            // Reset the form
            setAgentId(null);
            setAgentName('');
            setAgentPrompt('');
            setSelectedTools([]);
            setError(null);

            if (onAgentSaved) {
                onAgentSaved(); // Notify parent to refresh agents
            }
        } catch (err) {
            console.error('Error saving agent:', err);
            setError('Failed to save the agent. Please try again.');
        }
    };

    // Handle tool selection for the agent
    const handleToolSelectionLocal = (toolId, isSelected) => {
        setSelectedTools((prevSelectedTools) =>
            isSelected
                ? [...prevSelectedTools, toolId] // Add tool to selected list
                : prevSelectedTools.filter((id) => id !== toolId) // Remove tool from selected list
        );
    };

    return (
        <div className="p-4 border rounded shadow">
            <h2 className="text-xl font-bold mb-4">Create or Edit Agent</h2>
            {error && <div className="text-red-500 mb-4">{error}</div>}
            <div className="mb-4 flex items-center gap-4">
                <div className="flex-1">
                    <label className="block font-bold mb-2">Select Existing Agent</label>
                    <select
                        value={agentId || ''}
                        onChange={(e) => handleAgentSelection(e.target.value || null)}
                        className="w-full p-2 border rounded"
                    >
                        <option value="">-- Create New Agent --</option>
                        {agents.map((agent) => (
                            <option key={agent.id} value={agent.id}>
                                {agent.name}
                            </option>
                        ))}
                    </select>
                </div>
            </div>
            <input
                type="text"
                placeholder="Agent Name"
                value={agentName}
                onChange={(e) => setAgentName(e.target.value)}
                className="p-2 border rounded w-full mb-2"
                disabled={!!agentId} // Disable editing the name for existing agents
            />
            <textarea
                placeholder="Agent Prompt"
                value={agentPrompt}
                onChange={(e) => setAgentPrompt(e.target.value)}
                className="p-2 border rounded w-full mb-2"
            />
            <div className="mt-4">
                <h3 className="text-md font-semibold">Select Tools</h3>
                {/* Group tools by source */}
                {Object.entries(
                    allTools.reduce((groups, tool) => {
                        const source = tool.source || 'Unknown Source'; // Handle tools without a source
                        if (!groups[source]) groups[source] = [];
                        groups[source].push(tool);
                        return groups;
                    }, {})
                ).map(([source, tools]) => (
                    <div key={source} className="mb-4">
                        {/* Source subheading */}
                        <h4 className="text-sm font-bold mb-2">{source}</h4>
                        <div className="grid grid-cols-2 gap-4"> {/* Use a grid for multiple columns */}
                            {tools.map((tool) => (
                                <div key={tool.id} className="flex items-center">
                                    <input
                                        type="checkbox"
                                        checked={selectedTools.includes(tool.id)}
                                        onChange={(e) => handleToolSelectionLocal(tool.id, e.target.checked)}
                                        className="mr-2"
                                    />
                                    <span>{tool.name}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                ))}
            </div>
            <button
                onClick={handleSave}
                className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 transition mt-4"
            >
                {agentId ? 'Update Agent' : 'Save Agent'}
            </button>
            {agentId && (
                <button
                    onClick={() => handleDeleteAgent(agentId)}
                    className="bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600 transition mt-4 ml-4"
                >
                    Delete Agent
                </button>
            )}
        </div>
    );
};
