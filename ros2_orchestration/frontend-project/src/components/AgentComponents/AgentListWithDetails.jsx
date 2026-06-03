import React, { useEffect, useState, forwardRef, useImperativeHandle } from 'react';
import { fetchAgents, deleteAgent, updateToolSelection, fetchAllTools, updateAgent, addAgent } from '../../services/api';
import { AgentCreator } from './AgentCreator';

export const AgentListWithDetails = forwardRef((props, ref) => {
    const [agents, setAgents] = useState([]);
    const [allTools, setAllTools] = useState([]); // Global list of all tools
    const [expandedAgents, setExpandedAgents] = useState([]); // Track expanded agents

    // Function to refresh agents
    const refreshAgents = async () => {
        try {
            const agentsData = await fetchAgents();
            setAgents(agentsData);
        } catch (error) {
            console.error('Error fetching agents:', error);
        }
    };

    // Function to refresh tools
    const refreshTools = async () => {
        try {
            const toolsData = await fetchAllTools();
            setAllTools(toolsData);
        } catch (error) {
            console.error('Error refreshing tools:', error);
        }
    };

    // Expose the refresh functions to the parent component
    useImperativeHandle(ref, () => ({
        refreshAgents,
        refreshTools,
    }));

    // Fetch agents and tools on component mount
    useEffect(() => {
        const loadAgentsAndTools = async () => {
            await refreshAgents();
            await refreshTools();
        };

        loadAgentsAndTools();
    }, []);

    // Handle agent deletion
    const handleDeleteAgent = async (id) => {
        const confirmDelete = window.confirm('Are you sure you want to delete this agent?');
        if (!confirmDelete) return;

        try {
            await deleteAgent(id);
            setAgents((prevAgents) => prevAgents.filter((agent) => agent.id !== id));
        } catch (error) {
            console.error('Error deleting agent:', error);
        }
    };

    // Handle tool selection for an agent
    const handleToolSelection = async (agentId, toolId, isSelected) => {
        try {
            await updateToolSelection(agentId, toolId, isSelected);

            setAgents((prevAgents) =>
                prevAgents.map((agent) =>
                    agent.id === agentId
                        ? {
                              ...agent,
                              selectedTools: isSelected
                                  ? [...agent.selectedTools, agent.availableTools.find((tool) => tool.id === toolId)]
                                  : agent.selectedTools.filter((tool) => tool.id !== toolId),
                          }
                        : agent
                )
            );
        } catch (error) {
            console.error('Error updating tool selection:', error);
        }
    };

    // Toggle agent expansion
    const toggleAgentExpansion = (id) => {
        setExpandedAgents((prevExpanded) =>
            prevExpanded.includes(id)
                ? prevExpanded.filter((agentId) => agentId !== id) // Collapse if already expanded
                : [...prevExpanded, id] // Expand if not already expanded
        );
    };

    return (
        <div className="mb-4">
            <div className="mt-8">
                {/* Agent Creator */}
                <AgentCreator
                    agents={agents}
                    allTools={allTools}
                    handleSaveAgent={async (id, name, prompt, tools) => {
                        if (id) {
                            // Update existing agent
                            await updateAgent(id, { name, prompt, availableTools: tools });
                        } else {
                            // Create new agent
                            await addAgent({ name, prompt, availableTools: tools });
                        }
                        refreshAgents(); // Refresh the agent list
                    }}
                    handleDeleteAgent={handleDeleteAgent}
                    handleToolSelection={handleToolSelection}
                    onAgentSaved={refreshAgents}
                />
            </div>
            <h2 className="text-lg font-semibold">Agents</h2>
            <ul className="mt-2">
                {Array.isArray(agents) && agents.length > 0 ? (
                    agents.map((agent) => (
                        <li
                            key={agent.id}
                            className="border p-4 mb-4 rounded shadow"
                        >
                            {/* Top part of the element for toggling expansion */}
                            <div
                                className="flex justify-between items-center cursor-pointer"
                                onClick={() => toggleAgentExpansion(agent.id)}
                            >
                                <span className="font-semibold text-lg">{agent.name}</span>
                                <button
                                    onClick={(e) => {
                                        e.stopPropagation(); // Prevent triggering expansion
                                        handleDeleteAgent(agent.id);
                                    }}
                                    className="bg-red-500 text-white px-3 py-1 rounded hover:bg-red-600 transition"
                                >
                                    Delete
                                </button>
                            </div>

                            {/* Details section, only shown if the agent is expanded */}
                            {expandedAgents.includes(agent.id) && (
                                <div className="mt-4">
                                    {/* Prompt Section */}
                                    <div className="mb-4">
                                        <h3 className="text-md font-semibold mb-2">Prompt</h3>
                                        <textarea
                                            value={agent.prompt}
                                            readOnly
                                            className="p-2 border rounded w-full h-24 resize-none"
                                        />
                                    </div>
                                    {/* Tools Section */}
                                    <div>
                                        <h3 className="text-md font-semibold mb-2">Tools</h3>
                                        {/* Group tools by source */}
                                        {Object.entries(
                                            agent.availableTools.reduce((groups, tool) => {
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
                                                                checked={agent.selectedTools.some(
                                                                    (selectedTool) => selectedTool.id === tool.id
                                                                )}
                                                                onChange={(e) =>
                                                                    handleToolSelection(agent.id, tool.id, e.target.checked)
                                                                }
                                                                className="mr-2"
                                                            />
                                                            <span>{tool.name}</span>
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </li>
                    ))
                ) : (
                    <p className="text-gray-500">No agents available.</p>
                )}
            </ul>
        </div>
    );
});
