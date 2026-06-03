import React, { useState } from 'react';
import { addPreset, deletePreset } from '../../services/api'; // Ensure deletePreset is implemented in api.js

export const PresetManager = ({ presets, setPresets, handlePresetSelect }) => {
  const [selectedPreset, setSelectedPreset] = useState(''); // Currently selected preset
  const [newPresetName, setNewPresetName] = useState(''); // Name for the new preset

  // Handle preset selection
  const handlePresetChange = (event) => {
    const presetId = event.target.value;
    setSelectedPreset(presetId);
    if (handlePresetSelect) {
      handlePresetSelect(presetId); // Notify parent component of the selected preset
    }
  };

  // Handle creating a new preset
  const handleCreatePreset = async () => {
    if (!newPresetName) {
      alert('Please enter a name for the new preset.');
      return;
    }

    try {
      const newPreset = await addPreset({ name: newPresetName, system_prompt_id: 1 });

      // Update the presets list and select the newly created preset
      setPresets((prevPresets) => [...prevPresets, newPreset]);
      setSelectedPreset(newPreset.id); // Automatically select the new preset
      if (handlePresetSelect) {
        handlePresetSelect(newPreset.id); // Notify parent component of the new preset
      }

      setNewPresetName(''); // Reset the input field
      alert('Preset created successfully!');
    } catch (error) {
      console.error('Error creating preset:', error);
      alert('Failed to create preset.');
    }
  };

  // Handle deleting the selected preset
  const handleDeletePreset = async () => {
    if (!selectedPreset) {
      alert('Please select a preset to delete.');
      return;
    }

    const presetToDelete = presets.find((preset) => preset.id === parseInt(selectedPreset, 10));
    if (!presetToDelete) {
      alert('Selected preset not found.');
      return;
    }

    if (!window.confirm(`Are you sure you want to delete the preset "${presetToDelete.name}"?`)) {
      return;
    }

    try {
      const response = await deletePreset(presetToDelete.id); // Call the API to delete the preset
      console.log('Delete response:', response); // Log the response for debugging

      // Check if the response indicates success
      if (response.ok || response.message === 'Preset deleted successfully.') {
        setPresets((prevPresets) =>
          prevPresets.filter((preset) => preset.id !== presetToDelete.id)
        );
        setSelectedPreset(''); // Reset the selected preset
        alert('Preset deleted successfully!');
      } else {
        console.error('Failed to delete preset:', response.message || 'Unknown error');
        alert('Failed to delete the preset.');
      }
    } catch (error) {
      console.error('Error deleting preset:', error);
      alert('An error occurred while deleting the preset.');
    }
  };

  return (
    <div className="flex items-center gap-4">
      {/* Dropdown to select a preset */}
      <select
        value={selectedPreset || ''}
        onChange={handlePresetChange}
        className="p-2 border rounded flex-1"
      >
        <option value="" disabled>
          Select a preset
        </option>
        {presets.map((preset) => (
          <option key={preset.id} value={preset.id}>
            {preset.name}
          </option>
        ))}
      </select>
      <input
        type="text"
        placeholder="New Preset Name"
        value={newPresetName}
        onChange={(e) => setNewPresetName(e.target.value)}
        className="p-2 border rounded"
      />

      {/* Button to create a new preset */}
      <button
        onClick={handleCreatePreset}
        className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 transition"
      >
        Create Preset
      </button>

      {/* Button to delete the selected preset */}
      <button
        onClick={handleDeletePreset}
        className="bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600 transition"
      >
        Delete Selected Preset
      </button>
    </div>
  );
};
