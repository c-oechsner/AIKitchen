// src/components/recordpanel/LoadSnapModal.jsx
import React from 'react';

export default function LoadSnapModal({ snapList, onClose, recordState }) {
    const {
        selectedSnap,
        handleSelectSnap,
        handleLoadSelectedSnap
    } = recordState;

    return (
        <div className="fixed inset-0 bg-black bg-opacity-40 backdrop-blur-sm flex justify-center items-center z-50">
            <div className="bg-white p-6 rounded-xl shadow-xl w-full max-w-3xl max-h-[80vh] overflow-y-auto">
                <h2 className="text-xl font-bold mb-4">Load Snapshot</h2>

                <div className="space-y-2">
                    {Object.entries(snapList)
                        .sort((a, b) => new Date(b[1].date) - new Date(a[1].date))
                        .map(([id, entry]) => (
                            <div
                                key={id}
                                className={`p-3 border rounded cursor-pointer hover:bg-gray-100 ${selectedSnap === id ? "bg-blue-100 border-blue-400" : ""
                                    }`}
                                onClick={() => handleSelectSnap(id)}
                            >
                                <div><strong>Name:</strong> {entry.name || "(unnamed)"}</div>
                                <div><strong>Creator:</strong> {entry.creator || "-"}</div>
                                <div><strong>Date:</strong> {entry.date}</div>
                                <div><strong>Description:</strong> {entry.description || "-"}</div>
                            </div>
                        ))}
                </div>

                <div className="sticky bottom-0 left-0 bg-white mt-6 pt-4 border-t flex justify-end gap-4">
                    <button
                        onClick={onClose}
                        className="px-4 py-2 bg-gray-300 rounded hover:bg-gray-400"
                    >
                        Cancel
                    </button>
                    <button
                        disabled={!selectedSnap}
                        onClick={handleLoadSelectedSnap}
                        className="px-4 py-2 bg-blue-600 text-white rounded disabled:opacity-50 hover:bg-blue-700"
                    >
                        Add Selected
                    </button>
                </div>
            </div>
        </div>
    );
}
