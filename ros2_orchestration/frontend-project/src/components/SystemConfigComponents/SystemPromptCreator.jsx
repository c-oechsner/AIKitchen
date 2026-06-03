import React, { useState } from 'react';

export const SystemPromptCreator = ({
    systemPrompts,
    newPromptName,
    setNewPromptName,
    newPromptText,
    setNewPromptText,
    handleAddPrompt,
    onClose,
}) => {
    const [selectedPromptIndex, setSelectedPromptIndex] = useState(0);

    const handleDuplicatePrompt = () => {
        const selectedPrompt = systemPrompts[selectedPromptIndex];
        if (selectedPrompt) {
            setNewPromptName(`${selectedPrompt.name} (Copy)`);
            setNewPromptText(selectedPrompt.prompt);
        }
    };

    return (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex justify-center items-center z-50">
            <div className="bg-white p-6 rounded shadow-lg w-[800px]">
                <h3 className="text-xl font-bold mb-4">Create New System Prompt</h3>
                <div className="flex flex-col gap-4">
                    {/* Dropdown to select an existing prompt */}
                    <div className="flex items-center gap-4">
                        <select
                            value={selectedPromptIndex}
                            onChange={(e) => setSelectedPromptIndex(Number(e.target.value))}
                            className="p-2 border border-gray-300 rounded w-full flex-1"
                        >
                            {systemPrompts.map((prompt, index) => (
                                <option key={prompt.id} value={index}>
                                    {prompt.name}
                                </option>
                            ))}
                        </select>
                        <button
                            onClick={handleDuplicatePrompt}
                            className="bg-green-500 text-white px-4 py-2 rounded hover:bg-green-600 transition"
                        >
                            Duplicate Prompt
                        </button>
                    </div>

                    {/* Input for new prompt name */}
                    <input
                        type="text"
                        value={newPromptName}
                        onChange={(e) => setNewPromptName(e.target.value)}
                        placeholder="Prompt Name"
                        className="p-2 border border-gray-300 rounded"
                    />

                    {/* Textarea for new prompt text */}
                    <textarea
                        value={newPromptText}
                        onChange={(e) => setNewPromptText(e.target.value)}
                        placeholder="Prompt Text"
                        className="p-2 border border-gray-300 rounded h-32"
                    />

                    {/* Buttons */}
                    <div className="flex justify-end gap-2 mt-4">
                        <button
                            onClick={onClose}
                            className="p-2 text-gray-700 bg-gray-200 rounded hover:bg-gray-300"
                        >
                            Cancel
                        </button>
                        <button
                            onClick={() => {
                                handleAddPrompt();
                                onClose();
                            }}
                            className="p-2 text-white bg-blue-500 rounded hover:bg-blue-600"
                        >
                            Add Prompt
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};
