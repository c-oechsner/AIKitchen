import React, { useState, useEffect } from 'react';
import { AgentsPage } from '../pages/AgentsPage';
import {
    fetchAgents,
    fetchPresets,
    updateToolSelection,
    addPreset,
    deletePreset,
} from '../services/api';

export const AgentConfigWrapper = () => {
    // State for agents and presets
    const [agents, setAgents] = useState([]);
    const [presets, setPresets] = useState([]);
    const [newPresetName, setNewPresetName] = useState('');
    const [selectedPresetId, setSelectedPresetId] = useState(null);

    // Fetch agents and presets on component mount
    useEffect(() => {
        const loadData = async () => {
            try {
                const agentsData = await fetchAgents();
                setAgents(agentsData);

                const presetsData = await fetchPresets();
                setPresets(presetsData);
            } catch (err) {
                console.error('Error loading data:', err);
            }
        };

        loadData();
    }, []);

    // Handle tool selection for an agent
    const handleToolSelection = async (agentId, toolId, isSelected) => {
        try {
            await updateToolSelection(agentId, toolId, isSelected);
            setAgents((prev) =>
                prev.map((agent) =>
                    agent.id === agentId
                        ? {
                              ...agent,
                              selectedTools: agent.selectedTools.map((tool) =>
                                  tool.id === toolId ? { ...tool, is_selected: isSelected } : tool
                              ),
                          }
                        : agent
                )
            );
        } catch (err) {
            console.error('Error updating tool selection:', err);
        }
    };

    // Handle saving a new preset
    const handleSavePreset = async () => {
        const selectedTools = agents.flatMap((agent) =>
            agent.selectedTools
                .filter((tool) => tool.is_selected)
                .map((tool) => ({ agentId: agent.id, toolId: tool.id }))
        );

        if (newPresetName && selectedTools.length > 0) {
            try {
                const newPreset = await addPreset({ name: newPresetName, agentTools: selectedTools });
                setPresets((prev) => [...prev, { id: newPreset.id, name: newPresetName }]);
                setNewPresetName('');
            } catch (err) {
                console.error('Error saving preset:', err);
            }
        }
    };

    // Handle deleting a preset
    const handleDeletePreset = async (presetId) => {
        try {
            await deletePreset(presetId);
            setPresets((prev) => prev.filter((preset) => preset.id !== presetId));
            if (selectedPresetId === presetId) {
                setSelectedPresetId(null); // Clear the selected preset if it was deleted
            }
        } catch (err) {
            console.error('Error deleting preset:', err);
        }
    };

    // Handle loading a preset
    const handleLoadPreset = (presetId) => {
        const preset = presets.find((p) => p.id === presetId);
        if (preset) {
            const agentTools = preset.agentTools || [];
            setAgents((prev) =>
                prev.map((agent) => ({
                    ...agent,
                    selectedTools: agent.selectedTools.map((tool) => ({
                        ...tool,
                        is_selected: agentTools.some(
                            (at) => at.agentId === agent.id && at.toolId === tool.id
                        ),
                    })),
                }))
            );
            setSelectedPresetId(presetId);
        }
    };

    return (
        <AgentsPage
            agents={agents}
            setAgents={setAgents}
            presets={presets}
            newPresetName={newPresetName}
            setNewPresetName={setNewPresetName}
            handleToolSelection={handleToolSelection}
            handleSavePreset={handleSavePreset}
            handleDeletePreset={handleDeletePreset}
            handleLoadPreset={handleLoadPreset}
        />
    );
};
