import React, { useState, useEffect } from 'react';
import { SystemPromptSelector } from '../components/SystemConfigComponents/SystemPromptSelector';
import { SystemPromptCreator } from '../components/SystemConfigComponents/SystemPromptCreator';
import { AgentSelection } from '../components/SystemConfigComponents/AgentSelection';
import { RunButton } from '../components/Shared/RunButton';
import { PresetManager } from '../components/SystemConfigComponents/PresetManager';
import { RoslaunchConsole } from '../components/Shared/RoslaunchConsole'; // Import the new component
import {
    fetchPresets,
    fetchSystemPrompts,
    fetchPresetById,
    updatePreset,
    saveAgentsToDisk,
    createAgentModels,
    saveSystemPromptToDisk,
    addSystemPrompt,
    updatePresetAgents,
    restartRoslaunch,
    saveToolsToDisk,
    fetchAllTools,
} from '../services/api';
import { ExecutionLog } from '../components/Shared/ExecutionLog';

export const SystemConfigurationPage = ({ agents }) => {
    const [isCreatingPrompt, setIsCreatingPrompt] = useState(false);
    const [presets, setPresets] = useState([]);
    const [selectedPreset, setSelectedPreset] = useState('');
    const [selectedAgents, setSelectedAgents] = useState([]);
    const [presetSystemPrompt, setPresetSystemPrompt] = useState('');
    const [systemPrompts, setSystemPrompts] = useState([]);
    const [newPromptName, setNewPromptName] = useState('');
    const [newPromptText, setNewPromptText] = useState('');
    const [logMessages, setLogMessages] = useState([]);
    const [isLoading, setIsLoading] = useState(false);
    const [executionStatus, setExecutionStatus] = useState(null);

    const addLogMessage = (message) => {
        setLogMessages((prevMessages) => [...prevMessages, message]);
    };

    useEffect(() => {
        const loadPresetsAndPrompts = async () => {
            try {
                const fetchedPresets = await fetchPresets();
                setPresets(fetchedPresets);

                const fetchedSystemPrompts = await fetchSystemPrompts();
                setSystemPrompts(fetchedSystemPrompts);
            } catch (error) {
                console.error('Error loading presets or system prompts:', error);
            }
        };

        loadPresetsAndPrompts();
    }, []);

    const handlePresetSelect = async (presetId) => {
        setSelectedPreset(presetId);

        try {
            const preset = await fetchPresetById(presetId);

            setPresetSystemPrompt(preset.system_prompt_id || '');
            setSelectedAgents(preset.agents.map((agent) => agent.id) || []); // Extract agent IDs
        } catch (error) {
            console.error('Error fetching preset details:', error);
        }
    };

    const handleAgentSelection = (agentId, isSelected) => {
        setSelectedAgents((prevSelectedAgents) =>
            isSelected
                ? [...prevSelectedAgents, agentId]
                : prevSelectedAgents.filter((id) => id !== agentId)
        );
    };

    const handleSavePreset = async () => {
        if (!selectedPreset) {
            alert('Please select a preset first.');
            return;
        }

        const selectedPresetData = presets.find((preset) => preset.id === parseInt(selectedPreset, 10));

        if (!selectedPresetData) {
            alert('Invalid preset selected.');
            return;
        }

        try {
            // Update the preset's name and system prompt
            const updatedPreset = {
                name: selectedPresetData.name || 'Untitled Preset', // Ensure name is not empty
                system_prompt_id: presetSystemPrompt || null, // Ensure system_prompt_id is valid
            };

            if (!updatedPreset.system_prompt_id) {
                alert('Please select a system prompt.');
                return;
            }


            await updatePreset(selectedPreset, updatedPreset);

            // Update the agents associated with the preset
            await updatePresetAgents(selectedPreset, selectedAgents);

            alert('Preset saved successfully.');
        } catch (error) {
            console.error('Error updating preset:', error);
            alert('Failed to save preset.');
        }
    };

    const handleAddPrompt = async () => {
        if (newPromptName && newPromptText) {
            try {
                const newPrompt = await addSystemPrompt({
                    name: newPromptName,
                    prompt: newPromptText,
                });

                setSystemPrompts((prevPrompts) => [...prevPrompts, newPrompt]);
                setNewPromptName('');
                setNewPromptText('');
            } catch (error) {
                console.error('Error adding new prompt:', error);
            }
        }
    };

    const saveConfigurationToDisk = async () => {
        if (!selectedPreset) {
            alert('Please select a preset first.');
            return;
        }

        setLogMessages([]);
        setExecutionStatus('loading');

        try {
            addLogMessage('Starting configuration save process...');

            // Step 1: Fetch all tools and save them to disk
            addLogMessage('Fetching all tools...');
            const allTools = await fetchAllTools(); // Fetch all tools from the database
            addLogMessage(`Fetched ${allTools.length} tools.`);

            addLogMessage('Saving tools to disk...');
            const toolsResponse = await saveToolsToDisk(allTools, 'tools');
            addLogMessage(`Tools saved successfully to: ${toolsResponse.outputDir}`);

            // Step 2: Save agents to disk
            const selectedPrompt = systemPrompts.find((prompt) => prompt.id === presetSystemPrompt);
            if (!selectedPrompt) {
                throw new Error('Selected system prompt not found.');
            }
            addLogMessage('Saving agents to disk...');
            const selectedAgentsObject = agents.reduce((acc, agent) => {
                if (selectedAgents.includes(agent.id)) {
                    acc[agent.name] = agent.selectedTools || [];
                }
                return acc;
            }, {});
            const agentsResponse = await saveAgentsToDisk(selectedAgentsObject, 'generated_agents.py', selectedPrompt.prompt);
            addLogMessage(`Agents saved successfully to: ${agentsResponse.filePath}`);

            // Step 2b: Create Ollama models for each agent
            addLogMessage('Creating Ollama models for agents (this may take a moment)...');
            const modelsResponse = await createAgentModels(selectedAgentsObject);
            addLogMessage(`Ollama models ready: ${modelsResponse.modelFiles.map(m => m.agentName).join(', ')}`);

            // Step 3: Save system prompt to disk
            addLogMessage('Saving system prompt to disk...');
            const promptResponse = await saveSystemPromptToDisk(selectedPrompt);
            addLogMessage(`System prompt saved successfully to: ${promptResponse.filePath}`);

            // Step 4: Start or restart roslaunch
            addLogMessage('Starting or restarting roslaunch...');
            const roslaunchResponse = await restartRoslaunch();
            addLogMessage(roslaunchResponse.message);

            setExecutionStatus('success');
            addLogMessage('Configuration save process completed successfully.');
        } catch (error) {
            addLogMessage(`Error: ${error.message}`);
            console.error('Error:', error);
            setExecutionStatus('failure');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="p-6 min-h-screen">
            <h1 className="text-3xl font-bold mb-8 text-center">Preset Configuration</h1>

            {/* Select Preset Section */}
            <div className="border p-4 mb-4 rounded shadow">
                <h2 className="text-xl font-semibold mb-4">Select Preset</h2>
                <PresetManager
                    presets={presets}
                    setPresets={setPresets}
                    handlePresetSelect={handlePresetSelect}
                />
            </div>

            {/* Change Preset Name Section */}
            <div className="border p-4 mb-4 rounded shadow">
                <h2 className="text-xl font-semibold mb-4">Change Preset Name</h2>
                <input
                    type="text"
                    value={presets.find((p) => p.id === parseInt(selectedPreset, 10))?.name || ''}
                    placeholder="Enter new preset name"
                    onChange={(e) => {
                        const updatedName = e.target.value;
                        setPresets((prevPresets) =>
                            prevPresets.map((preset) =>
                                preset.id === parseInt(selectedPreset, 10)
                                    ? { ...preset, name: updatedName }
                                    : preset
                            )
                        );
                    }}
                    className="p-2 border rounded flex-1"
                />
            </div>

            {/* System Prompt Selector Section */}
            <div className="border p-4 mb-4 rounded shadow">
                <h2 className="text-xl font-semibold mb-4">Select System Prompt</h2>
                <SystemPromptSelector
                    systemPrompts={systemPrompts}
                    selectedPromptIndex={presetSystemPrompt}
                    setSelectedPromptIndex={setPresetSystemPrompt}
                    setIsCreatingPrompt={setIsCreatingPrompt}
                    setSystemPrompts={setSystemPrompts}
                />
            </div>

            {/* Agent Selection Section */}
            <div className="border p-4 mb-4 rounded shadow">
                <h2 className="text-xl font-semibold mb-4">Select Agents</h2>
                <AgentSelection
                    agents={agents}
                    selectedAgents={selectedAgents}
                    handleAgentSelection={handleAgentSelection}
                />
            </div>

            {/* Save Preset Button */}
            <div className="flex justify-end mb-8">
                <button
                    onClick={handleSavePreset}
                    className="bg-green-500 text-white px-6 py-2 rounded hover:bg-green-600 transition"
                >
                    Save Preset
                </button>
            </div>

            {/* Run Button */}
            <div className="mb-4">
                <RunButton onClickMethod={saveConfigurationToDisk} />
            </div>

            {/* Step-by-Step Output */}
            <ExecutionLog executionStatus={executionStatus} logMessages={logMessages} />

            {/* Roslaunch Console Output */}
            <RoslaunchConsole />

            {/* System Prompt Creator Modal */}
            {isCreatingPrompt && (
                <SystemPromptCreator
                    systemPrompts={systemPrompts}
                    newPromptName={newPromptName}
                    setNewPromptName={setNewPromptName}
                    newPromptText={newPromptText}
                    setNewPromptText={setNewPromptText}
                    handleAddPrompt={handleAddPrompt}
                    onClose={() => setIsCreatingPrompt(false)}
                />
            )}
        </div>
    );
};
