import React, { useState, useEffect } from 'react';
import { SystemPromptSection } from './SystemConfigComponents/SystemPromptSection';
import { ToolsSection } from './SystemConfigComponents/ToolsSection';
import { Header } from './Shared/Header';

export const SystemConfig = () => {
    const [systemPrompts, setSystemPrompts] = useState([]);
    const [selectedPromptIndex, setSelectedPromptIndex] = useState(0);
    const [newPromptName, setNewPromptName] = useState('');
    const [newPromptText, setNewPromptText] = useState('');
    const [presets, setPresets] = useState([]);
    const [newPresetName, setNewPresetName] = useState('');
    const [agents, setAgents] = useState([]);
    const [selectedPresetId, setSelectedPresetId] = useState(null); // Track the selected preset
    const baseUrl = 'http://192.168.178.97:5000/api';
    useEffect(() => {
        // Fetch system prompts
        fetch(`${baseUrl}/system-prompts`)
            .then((res) => res.json())
            .then((data) => setSystemPrompts(data));

        // Fetch tool presets
        fetch(`${baseUrl}/tool-presets`)
            .then((res) => res.json())
            .then((data) => {
                console.log('Fetched presets:', data); // Debugging line
                setPresets(data);
            });

        // Fetch agents and their tools
        fetch(`${baseUrl}/agent-tools`)
            .then((res) => res.json())
            .then((data) => {
                console.log('Fetched agent tools:', data); // Debugging line
                const groupedTools = data.reduce((acc, tool) => {
                    if (!acc[tool.agent_name]) {
                    acc[tool.agent_name] = [];
                }
                acc[tool.agent_name].push({
                    name: tool.tool_name,
                    source: tool.source, // Ensure source is included
                    is_selected: tool.is_selected,
                });
                return acc;
            }, {});
            setAgents(
                Object.keys(groupedTools).map((agentName) => ({
                    name: agentName,
                    tools: groupedTools[agentName],
                }))
            );
        });
    }, []);

    const handleAddPrompt = () => {
        if (newPromptName && newPromptText) {
            fetch(`${baseUrl}/system-prompts`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: newPromptName, prompt: newPromptText }),
            })
                .then((res) => res.json())
                .then((newPrompt) => {
                    setSystemPrompts((prev) => [...prev, newPrompt]);
                    setNewPromptName('');
                    setNewPromptText('');
                });
        }
    };

    const handleToolSelection = (agentName, toolName, isSelected) => {
        setAgents((prev) =>
            prev.map((agent) =>
                agent.name === agentName
                    ? {
                          ...agent,
                          tools: agent.tools.map((tool) =>
                              tool.name === toolName ? { ...tool, is_selected: isSelected } : tool
                          ),
                      }
                    : agent
            )
        );

        fetch(`${baseUrl}/agent-tools`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agentName, toolName, isSelected }),
        });
    };

    const handleSavePreset = () => {
        console.log('New Preset Name:', newPresetName); // Debugging line
        console.log('Agents:', agents); // Debugging line

        // Extract selected tools from agents
        const selectedTools = agents.flatMap((agent) =>
            agent.tools
                .filter((tool) => tool.is_selected)
                .map((tool) => ({ agentName: agent.name, toolName: tool.name }))
        );

        console.log('Selected Tools:', selectedTools); // Debugging line

        if (newPresetName && selectedTools.length > 0) {
            fetch(`${baseUrl}/tool-presets`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: newPresetName, agentTools: selectedTools }),
            })
                .then((res) => {
                    if (!res.ok) {
                        throw new Error(`Failed to save preset: ${res.statusText}`);
                    }
                    return res.json();
                })
                .then((newPreset) => {
                    console.log('Preset saved successfully:', newPreset);
                    setPresets((prev) => {
                        const previousPresets = Array.isArray(prev) ? prev : []; // Ensure prev is an array
                        return [
                            ...previousPresets,
                            { id: newPreset.id, name: newPresetName, agentTools: selectedTools },
                        ];
                    });
                    setNewPresetName('');
                    setSelectedPresetId(newPreset.id); // Automatically select the new preset
                    console.log('Selected Preset ID:', newPreset.id); // Debugging line
                })
                .catch((err) => {
                    console.error('Error saving preset:', err);
                });
        } else {
            console.error('Preset name or selected tools are invalid.');
        }
    };

    const handleDeletePreset = (presetId) => {
        console.log('Deleting preset with ID:', presetId); // Debugging line

        fetch(`${baseUrl}/tool-presets/${presetId}`, {
            method: 'DELETE',
        })
            .then((res) => {
                if (!res.ok) {
                    throw new Error(`Failed to delete preset: ${res.statusText}`);
                }
                setPresets((prev) => prev.filter((preset) => preset.id !== presetId));
                if (selectedPresetId === presetId) {
                    setSelectedPresetId(null); // Clear the selected preset if it was deleted
                }
            })
            .catch((err) => {
                console.error('Error deleting preset:', err);
            });
    };

    const handleLoadPreset = (presetId) => {
        const preset = presets.find((p) => p.id === presetId);
        if (preset) {
            const agentTools = preset.agentTools || []; // Ensure agentTools is always an array
            setAgents((prev) =>
                prev.map((agent) => ({
                    ...agent,
                    tools: agent.tools.map((tool) => ({
                        ...tool,
                        is_selected: agentTools.some(
                            (at) => at.agentName === agent.name && at.toolName === tool.name
                        ),
                    })),
                }))
            );
            setSelectedPresetId(presetId); // Update the selected preset
        } else {
            console.error('Preset not found:', presetId);
        }
    };

    const handleLoadToDisk = () => {
        const selectedPrompt = systemPrompts[selectedPromptIndex];

        fetch(`${baseUrl}/load-system-prompt-to-disk`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ selectedPrompt }),
        })
            .then((res) => res.json())
            .then((data) => {
                console.log(data.message);
                alert(`System prompt file created: ${data.filePath}`);
            })
            .catch((err) => {
                console.error('Error:', err);
                alert('Failed to create system prompt file.');
            });
    };
    const handleLoadToolsToDisk = () => {
        fetch(`${baseUrl}/load-tools-to-disk`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ agents }),
        })
            .then((res) => res.json())
            .then((data) => {
                console.log(data.message);
                alert(`Python file created: ${data.filePath}`);
            })
            .catch((err) => {
                console.error('Error:', err);
                alert('Failed to create Python file.');
            });
    };

    return (
        <>
            <Header title="RoboKitchen"/>
            <div className='flex flex-col gap-8 p-4 bg-gray-50'>
                <SystemPromptSection
                    systemPrompts={systemPrompts}
                    selectedPromptIndex={selectedPromptIndex}
                    setSelectedPromptIndex={setSelectedPromptIndex}
                    newPromptName={newPromptName}
                    setNewPromptName={setNewPromptName}
                    newPromptText={newPromptText}
                    setNewPromptText={setNewPromptText}
                    handleAddPrompt={handleAddPrompt}
                />

                <ToolsSection
                    agents={agents}
                    handleToolSelection={handleToolSelection}
                    presets={presets}
                    newPresetName={newPresetName}
                    setNewPresetName={setNewPresetName}
                    handleSavePreset={handleSavePreset}
                    handleLoadPreset={handleLoadPreset}
                    selectedPresetId={selectedPresetId}
                    handleDeletePreset={handleDeletePreset}
                />

                {/* Load to Disk Button */}
                <div className='flex justify-end mt-8'>
                    <button
                        onClick={handleLoadToDisk}
                        className='p-2 text-white bg-green-500 rounded hover:bg-green-600'
                    >
                        Load Prompt to Disk
                    </button>
                    <button
                        onClick={handleLoadToolsToDisk}
                        className='p-2 text-white bg-green-500 rounded hover:bg-green-600'
                    >
                        Load Tools to Disk
                    </button>
                </div>
            </div>
        </>
    );
};
