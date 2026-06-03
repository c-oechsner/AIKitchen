import React from 'react';

export const ToolsSection = ({
    agents,
    handleToolSelection,
    presets,
    newPresetName,
    setNewPresetName,
    handleSavePreset,
    handleLoadPreset,
    handleDeletePreset,
    selectedPresetId,
}) => {
    return (
        <div className='flex flex-col gap-8'>
            {/* Tools Selection Section for Each Agent */}
            {agents && agents.length > 0 ? (
                agents.map((agent) => (
                    <div key={agent.name} className='flex flex-col gap-4'>
                        <h2 className='font-bold'>Select Tools for {agent.name}:</h2>
                        {agent.tools && agent.tools.length > 0 ? (
                            agent.tools.map((tool, index) => (
                                <label key={index} className='flex items-center gap-2'>
                                    <input
                                        type='checkbox'
                                        checked={tool.is_selected || false}
                                        onChange={(e) =>
                                            handleToolSelection(agent.name, tool.name, e.target.checked)
                                        }
                                        className='w-4 h-4'
                                    />
                                    {/* Display the source and tool name */}
                                    <span>{tool.source}.{tool.name}</span>
                                </label>
                            ))
                        ) : (
                            <p className='text-gray-500'>No tools available for this agent.</p>
                        )}
                    </div>
                ))
            ) : (
                <p className='text-gray-500'>No agents available.</p>
            )}

            {/* Tool Presets Section */}
            <div className="flex gap-2">
                <input
                    type='text'
                    value={newPresetName}
                    onChange={(e) => setNewPresetName(e.target.value)}
                    placeholder='New Preset Name'
                    className='p-2 border border-gray-300 rounded'
                />
                <select
                    value={selectedPresetId || ''}
                    onChange={(e) => handleLoadPreset(Number(e.target.value))}
                    className="p-2 border border-gray-300 rounded"
                >
                    <option value="">Select a Preset</option>
                    {presets.map((preset) => (
                        <option key={preset.id} value={preset.id}>
                            {preset.name}
                        </option>
                    ))}
                </select>
                <button
                    onClick={handleSavePreset}
                    className='p-2 text-white bg-blue-500 rounded hover:bg-blue-600'
                >
                    Save Preset
                </button>
                <button
                    onClick={() => handleDeletePreset(selectedPresetId)}
                    className="p-2 text-white bg-red-500 rounded hover:bg-red-600"
                    disabled={!selectedPresetId} // Disable if no preset is selected
                >
                    Delete Preset
                </button>
            </div>
        </div>
    );
};
