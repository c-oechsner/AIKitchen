// src/components/recordpanel/RoutineForm.jsx
import React from 'react';

export default function RoutineForm({
    routineID,
    routineName,
    description,
    creator,
    onNewRoutine,
    onLoadClick,
    onCopyRoutine,
    onSaveRoutine,
    onDeleteRoutine,
    onAddStep,
    recordState
}) {
    const { setRoutineName, setDescription, setCreator } = recordState;

    return (
        <div className="routine-form space-y-4">
            <h4 className="text-md font-semibold">Routine Details</h4>

            {/* Action buttons */}
            <div className="grid grid-cols-5 gap-2">
                <button
                    onClick={onNewRoutine}
                    className="p-2 bg-emerald-600 text-white rounded text-sm hover:bg-emerald-700"
                >
                    New
                </button>
                <button
                    onClick={onLoadClick}
                    className="p-2 bg-purple-600 text-white rounded text-sm hover:bg-purple-700"
                >
                    Load
                </button>
                <button
                    disabled={routineID === ""}
                    onClick={onCopyRoutine}
                    className="p-2 bg-amber-500 text-white rounded text-sm hover:bg-amber-600 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    Copy
                </button>
                <button
                    disabled={routineID === ""}
                    onClick={onSaveRoutine}
                    className="p-2 bg-blue-500 text-white rounded text-sm hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    Save
                </button>
                <button
                    disabled={routineID === ""}
                    onClick={onDeleteRoutine}
                    className="p-2 bg-red-700 text-white rounded text-sm hover:bg-red-800 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    Delete
                </button>
            </div>

            {/* Form fields */}
            <div className="space-y-3">
                <div>
                    <label className="block text-sm font-semibold mb-1">ID</label>
                    <input
                        type="text"
                        value={routineID}
                        readOnly
                        className="w-full p-2 border border-gray-300 rounded bg-gray-100 text-sm"
                    />
                </div>

                <div>
                    <label className="block text-sm font-semibold mb-1">Routine Name</label>
                    <input
                        type="text"
                        value={routineName}
                        onChange={(e) => setRoutineName(e.target.value)}
                        className="w-full p-2 border border-gray-300 rounded text-sm"
                    />
                </div>

                <div>
                    <label className="block text-sm font-semibold mb-1">Description</label>
                    <textarea
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                        className="w-full p-2 border border-gray-300 rounded resize-none text-sm"
                        rows={3}
                    />
                </div>

                <div>
                    <label className="block text-sm font-semibold mb-1">Creator</label>
                    <input
                        type="text"
                        value={creator}
                        onChange={(e) => setCreator(e.target.value)}
                        className="w-full p-2 border border-gray-300 rounded text-sm"
                    />
                </div>

                <button
                    onClick={onAddStep}
                    className="w-full p-2 bg-black text-white rounded text-sm hover:bg-gray-800"
                >
                    Add Step
                </button>
            </div>
        </div>
    );
}
