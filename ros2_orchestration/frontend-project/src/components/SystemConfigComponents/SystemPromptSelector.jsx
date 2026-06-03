import React from 'react';
import { BASE_API_URL } from '../../constants.js';

export const SystemPromptSelector = ({
    systemPrompts,
    selectedPromptIndex,
    setSelectedPromptIndex,
    setIsCreatingPrompt,
    setSystemPrompts,
}) => {
    const handleDeletePrompt = async () => {
        if (selectedPromptIndex === null || selectedPromptIndex < 0 || selectedPromptIndex >= systemPrompts.length) {
            alert('Please select a valid system prompt to delete.');
            return;
        }

        // Find the selected prompt by its index
        const selectedPrompt = systemPrompts[selectedPromptIndex];
        if (!selectedPrompt) {
            alert('Selected system prompt not found.');
            return;
        }

        if (!window.confirm(`Are you sure you want to delete the system prompt "${selectedPrompt.name}"?`)) {
            return;
        }

        try {
            const response = await fetch(`${BASE_API_URL}/api/system-prompts/${selectedPrompt.id}`, {
                method: 'DELETE',
            });

            if (response.ok) {
                setSystemPrompts((prevPrompts) =>
                    prevPrompts.filter((prompt) => prompt.id !== selectedPrompt.id)
                );
                alert('System prompt deleted successfully.');

                // Reset the selected prompt index
                setSelectedPromptIndex(null);
            } else {
                const errorData = await response.json();
                console.error('Error deleting system prompt:', errorData.error);
                alert('Failed to delete system prompt.');
            }
        } catch (error) {
            console.error('Error deleting system prompt:', error);
            alert('An error occurred while deleting the system prompt.');
        }
    };

    const handlePromptChange = (event) => {
        const selectedId = parseInt(event.target.value, 10);
        const selectedIndex = systemPrompts.findIndex((prompt) => prompt.id === selectedId);
        console.log('Selected System Prompt ID:', selectedId); // Debug log
        setSelectedPromptIndex(selectedIndex);
    };

    return (
        <div className="flex flex-col gap-4">
            <h2 className="text-xl font-bold">System Prompts:</h2>

            {/* Flex row for dropdown and button */}
            <div className="flex items-center gap-4">
                {/* Dropdown for selecting a system prompt */}
                <select
                    value={systemPrompts[selectedPromptIndex]?.id || ''}
                    onChange={handlePromptChange}
                    className="p-2 border border-gray-300 rounded flex-1"
                >
                    <option value="">-- Select a System Prompt --</option>
                    {systemPrompts.map((prompt) => (
                        <option key={prompt.id} value={prompt.id}>
                            {prompt.name}
                        </option>
                    ))}
                </select>

                {/* Button to create a new system prompt */}
                <button
                    onClick={() => setIsCreatingPrompt(true)}
                    className="p-2 text-white bg-blue-500 rounded hover:bg-blue-600"
                >
                    Create New System Prompt
                </button>
                <button
                    onClick={handleDeletePrompt}
                    className="bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600 transition"
                >
                    Delete Selected System Prompt
                </button>
            </div>

            {/* Display the selected system prompt */}
            <div className="flex flex-col gap-2">
                <label htmlFor="selectedPrompt" className="font-bold">
                    Selected Prompt:
                </label>
                <textarea
                    id="selectedPrompt"
                    value={
                        systemPrompts[selectedPromptIndex]?.prompt || ''
                    } // Ensure the correct prompt text is displayed
                    readOnly
                    className="p-2 border border-gray-300 rounded h-24"
                />
            </div>
        </div>
    );
};
