// src/components/recordpanel/StepList.jsx
import React from 'react';
import { DragDropContext, Droppable, Draggable } from '@hello-pangea/dnd';
import { Trash2, Play, Plus, Heart } from 'lucide-react';
import ReactDOM from 'react-dom';

export default function StepList({
    steps,
    onPlayStep,
    onDeleteStep,
    onMoveStep,
    onInsertStep,
    onSaveSnap,
    snapPopupIndex,
    recordState
}) {
    const {
        snapName,
        setSnapName,
        snapDesc,
        setSnapDesc,
        setSteps,
        handleOpenSnapPopup,
        handleSaveSnap,
        setMenuOpenIndex,
        menuOpenIndex,
        handleShowSnapList,
        buttonRef
    } = recordState;

    const handleDragEnd = async (result) => {
        const { source, destination } = result;

        if (!destination) return;
        if (source.index === destination.index) return;

        const reordered = Array.from(steps);
        const [moved] = reordered.splice(source.index, 1);
        reordered.splice(destination.index, 0, moved);

        // Optimistically update UI
        if (setSteps) {
            setSteps(reordered);
        }

        try {
            await onMoveStep(source.index, destination.index);
        } catch (err) {
            console.error("Move failed:", err);
            window.alert("Failed to move step.");
        }
    };

    const isStepChanged = (step, prev, field) => {
        if (!prev) return true;
        if (Array.isArray(step[field])) {
            return JSON.stringify(step[field]) !== JSON.stringify(prev[field]);
        }
        return step[field] !== prev[field];
    };

    return (
        <div className="step-list h-full overflow-hidden">
            <h3 className="text-lg font-semibold mb-4">Routine Steps</h3>

            <DragDropContext onDragEnd={handleDragEnd}>
                <Droppable droppableId="routine-steps" direction="horizontal">
                    {(provided) => (
                        <div className="w-full h-full overflow-x-auto relative z-0">
                            <div
                                ref={provided.innerRef}
                                {...provided.droppableProps}
                                className="flex flex-row gap-4 p-2 min-h-[180px]"
                            >
                                {steps.map((step, index) => {
                                    const prev = index > 0 ? steps[index - 1] : null;

                                    return (
                                        <Draggable draggableId={`step-${index}`} index={index} key={`step-${index}`}>
                                            {(provided) => (
                                                <div
                                                    ref={provided.innerRef}
                                                    {...provided.draggableProps}
                                                    {...provided.dragHandleProps}
                                                    className="relative p-4 rounded-xl shadow bg-white border w-48 shrink-0 z-10"
                                                >
                                                    {/* Play button */}
                                                    <button
                                                        onClick={() => onPlayStep(index)}
                                                        className="absolute top-2 left-2 text-gray-400 hover:text-green-500"
                                                    >
                                                        <Play size={16} />
                                                    </button>

                                                    {/* Save snap button */}
                                                    <button
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            handleOpenSnapPopup(index);
                                                        }}
                                                        className="absolute bottom-2 right-2 text-gray-400 hover:text-pink-500"
                                                    >
                                                        <Heart size={16} />
                                                    </button>

                                                    {/* Snap popup */}
                                                    {snapPopupIndex === index && (
                                                        <div
                                                            className="absolute z-50 bg-white border rounded shadow-lg p-3 w-56 bottom-10 right-0"
                                                            onClick={(e) => e.stopPropagation()}
                                                        >
                                                            <div className="mb-2">
                                                                <label className="block text-xs font-semibold mb-1">Name</label>
                                                                <input
                                                                    value={snapName}
                                                                    onChange={(e) => setSnapName(e.target.value)}
                                                                    className="w-full px-2 py-1 border rounded text-sm"
                                                                />
                                                            </div>
                                                            <div className="mb-2">
                                                                <label className="block text-xs font-semibold mb-1">Description</label>
                                                                <input
                                                                    value={snapDesc}
                                                                    onChange={(e) => setSnapDesc(e.target.value)}
                                                                    className="w-full px-2 py-1 border rounded text-sm"
                                                                />
                                                            </div>
                                                            <div className="flex justify-end gap-2 mt-2">
                                                                <button
                                                                    onClick={() => recordState.setSnapPopupIndex(null)}
                                                                    className="px-2 py-1 text-xs bg-gray-200 rounded hover:bg-gray-300"
                                                                >
                                                                    Cancel
                                                                </button>
                                                                <button
                                                                    onClick={async () => {
                                                                        await handleSaveSnap(index, snapName, snapDesc);
                                                                    }}
                                                                    className="px-2 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700"
                                                                >
                                                                    OK
                                                                </button>
                                                            </div>
                                                        </div>
                                                    )}

                                                    {/* Delete button */}
                                                    <button
                                                        onClick={() => onDeleteStep(index)}
                                                        className="absolute top-2 right-2 text-gray-400 hover:text-red-500"
                                                    >
                                                        <Trash2 size={16} />
                                                    </button>

                                                    {/* Step Info */}
                                                    <div className="text-sm font-semibold mb-2">Step {index + 1}</div>

                                                    <div className={`text-xs text-gray-500 ${isStepChanged(step, prev, 'joints') ? 'font-bold' : ''}`}>
                                                        Joints: [{Array.isArray(step.joints) ? step.joints.map(j => j?.toFixed(0)).join(', ') : 'N/A'}]
                                                    </div>

                                                    <div className={`text-xs text-gray-500 ${isStepChanged(step, prev, 'lift') ? 'font-bold' : ''}`}>
                                                        Lift: {typeof step.lift === 'number' ? step.lift.toFixed(2) : 'N/A'}
                                                    </div>

                                                    <div className={`text-xs text-gray-500 ${isStepChanged(step, prev, 'carriage') ? 'font-bold' : ''}`}>
                                                        Carriage: {typeof step.carriage === 'number' ? step.carriage.toFixed(2) : 'N/A'}
                                                    </div>

                                                    <div className={`text-xs text-gray-500 ${isStepChanged(step, prev, 'gripper') ? 'font-bold' : ''}`}>
                                                        Gripper: {typeof step.gripper === 'number' ? step.gripper.toFixed(2) : 'N/A'}
                                                    </div>

                                                    {/* Plus Button & Menu */}
                                                    <div className="absolute -right-4 top-1/2 transform -translate-y-1/2">
                                                        <button
                                                            ref={buttonRef}
                                                            onClick={(e) => {
                                                                e.stopPropagation();
                                                                setMenuOpenIndex(index);
                                                            }}
                                                            className="text-gray-400 hover:text-green-500"
                                                        >
                                                            <Plus size={16} />
                                                        </button>

                                                        {menuOpenIndex === index &&
                                                            ReactDOM.createPortal(
                                                                <div
                                                                    className="fixed z-[999] bg-white border rounded shadow-lg w-40"
                                                                    style={{
                                                                        position: 'absolute',
                                                                        top: buttonRef.current?.getBoundingClientRect().top + window.scrollY + 20,
                                                                        left: buttonRef.current?.getBoundingClientRect().left + window.scrollX + 20,
                                                                    }}
                                                                    onClick={(e) => e.stopPropagation()}
                                                                >
                                                                    <button
                                                                        onClick={() => {
                                                                            onInsertStep(index + 1);
                                                                            setMenuOpenIndex(null);
                                                                        }}
                                                                        className="block w-full px-4 py-2 text-sm hover:bg-gray-100"
                                                                    >
                                                                        Insert Current
                                                                    </button>
                                                                    <button
                                                                        onClick={async () => {
                                                                            handleShowSnapList();
                                                                        }}
                                                                        className="block w-full px-4 py-2 text-sm hover:bg-gray-100"
                                                                    >
                                                                        Insert Fav
                                                                    </button>
                                                                </div>,
                                                                document.getElementById("portal-root") || document.body
                                                            )}
                                                    </div>
                                                </div>
                                            )}
                                        </Draggable>
                                    );
                                })}

                                {provided.placeholder}
                            </div>
                        </div>
                    )}
                </Droppable>
            </DragDropContext>
        </div>
    );
}
