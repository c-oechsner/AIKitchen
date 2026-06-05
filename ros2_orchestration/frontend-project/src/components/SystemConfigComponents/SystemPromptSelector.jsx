import React from 'react';
import { BASE_API_URL } from '../../constants.js';

export const SystemPromptSelector = ({
    systemPrompts,
    selectedPromptIndex,   // DB id (prop name kept for API compatibility)
    setSelectedPromptIndex,
    setIsCreatingPrompt,
    setSystemPrompts,
}) => {
    const selectedId = selectedPromptIndex;
    const selectedPrompt = systemPrompts.find((p) => p.id === selectedId) || null;

    const handleDeletePrompt = async () => {
        if (!selectedPrompt) {
            alert('Please select a valid system prompt to delete.');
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
                setSystemPrompts((prev) => prev.filter((p) => p.id !== selectedPrompt.id));
                setSelectedPromptIndex(null);
                alert('System prompt deleted successfully.');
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
        const id = parseInt(event.target.value, 10);
        setSelectedPromptIndex(isNaN(id) ? null : id);
    };

    return (
        <div className="flex flex-col gap-4">
            <h2 className="text-xl font-bold">System Prompts:</h2>

            <div className="flex items-center gap-4">
                <select
                    value={selectedId ?? ''}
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

            <div className="flex flex-col gap-2">
                <label htmlFor="selectedPrompt" className="font-bold">
                    Selected Prompt:
                </label>
                <textarea
                    id="selectedPrompt"
                    value={selectedPrompt?.prompt || ''}
                    readOnly
                    className="p-2 border border-gray-300 rounded h-24"
                />
            </div>
        </div>
    );
};
