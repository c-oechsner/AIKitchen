import React, { useEffect } from 'react';
import { Trash2, Play, Plus, Heart } from 'lucide-react';
import ReactDOM from 'react-dom';
import { useRos } from './RosProvider';
import { DragDropContext, Droppable, Draggable } from '@hello-pangea/dnd';

export const RecordControl = () => {
    const {routineID, setId,
        creator, setCreator,
        description, setDescription,
        steps, setSteps,
        routineName, setRoutineName,
        addNewStep, getRoutines, deleteStep, moveStep,
        saveSnap, listSnaps, playStep, insertStep,
        newRoutine, loadRoutine, saveRoutine, copyRoutine, deleteRoutine, getFromDB,
        moveGripper
    } = useRos();

    // for loading routines
    const [routineList, setRoutineList] = React.useState(null);
    const [selectedRoutine, setSelectedRoutine] = React.useState(null);
    // for loading and inserting snaps
    const [snapList, setSnapList] = React.useState(null)
    const [menuOpenIndex, setMenuOpenIndex] = React.useState(null);
    const [selectedSnap, setSelectedSnap] = React.useState(null)
    // for saving snaps
    const [snapName, setSnapName] = React.useState("");
    const [snapDesc, setSnapDesc] = React.useState("");
    const [snapPopupIndex, setSnapPopupIndex] = React.useState(null);
    const [sliderValue, setSliderValue] = React.useState(0);
    const isResetting = React.useRef(false);
    const buttonRef = React.useRef(null);

    useEffect(() => {
        const handleEsc = (e) => {
            if (e.key === 'Escape') {
                setRoutineList(null);
                setSnapPopupIndex(null);
                setSnapList(null);
                setMenuOpenIndex(null);
                setSelectedRoutine(null);
                setSelectedSnap(null);
            }
        };
        window.addEventListener('keydown', handleEsc);
        return () => window.removeEventListener('keydown', handleEsc);
    }, []);

    useEffect(() => {
        const close = () => setMenuOpenIndex(null);
        window.addEventListener('click', close);
        return () => window.removeEventListener('click', close);
    }, []);

    const moveSlider = async (direction) => {
        const res = await moveGripper(direction)
        }


    const deleteRoutineClick = async () => {
        const confirmed = window.confirm(`Delete routine ${routineName}?`);
        if (!confirmed) return;
        await deleteRoutine(routineID, false);
    }

    const deleteStepClick = async (index) => {
        const confirmed = window.confirm(`Delete step ${index + 1}?`);
        if (!confirmed) return;
        const res = await deleteStep(index);
    };

    const loadClick = async () => {
        const result = await getRoutines();
        const res = await setRoutineList(result);
    }

    return (<>
            <header className='p-2 text-white bg-green-700'><h1>Robot Record Control</h1></header>
            <div className='flex flex-row gap-8 p-4 bg-gray-50'>
                <DragDropContext
                    onDragEnd={async (result) => {
                        const { source, destination } = result;

                        if (!destination) return; // dropped outside the list
                        if (source.index === destination.index) return; // dropped at same spot

                        const reordered = Array.from(steps);
                        const [moved] = reordered.splice(source.index, 1);
                        reordered.splice(destination.index, 0, moved);

                        setSteps(reordered);

                        try {
                            await moveStep(source.index, destination.index);
                        } catch (err) {
                            console.error("Move failed:", err);
                            window.alert("Failed to move step.");
                        }
                    }}
                >
                    <Droppable droppableId="routine-steps" direction="horizontal">
                        {(provided) => (
                            <div className="w-full overflow-x-auto relative z-0">
                                <div
                                    ref={provided.innerRef}
                                    {...provided.droppableProps}
                                    className="flex flex-row gap-4 p-2 min-h-[180px]"
                                >
                                    {steps.map((step, index) => {
                                        const prev = index > 0 ? steps[index - 1] : null;

                                        const changed = (field) => {
                                            if (!prev) return true;
                                            if (Array.isArray(step[field])) {
                                                return JSON.stringify(step[field]) !== JSON.stringify(prev[field]);
                                            }
                                            return step[field] !== prev[field];
                                        };

                                        return (
                                            <Draggable draggableId={`step-${index}`} index={index} key={`step-${index}`}>
                                                {(provided) => (
                                                    <div
                                                        ref={provided.innerRef}
                                                        {...provided.draggableProps}
                                                        {...provided.dragHandleProps}
                                                        className="relative p-4 rounded-xl shadow bg-white border w-48 shrink-0 z-10"
                                                    >
                                                        {/* Icons */}
                                                        <button
                                                            onClick={() => playStep(index)}
                                                            className="absolute top-2 left-2 text-gray-400 hover:text-green-500"
                                                        >
                                                            <Play size={16} />
                                                        </button>
                                                        <button
                                                            onClick={(e) => {
                                                                e.stopPropagation();
                                                                setSnapPopupIndex(index);
                                                                setSnapName("");
                                                                setSnapDesc("");
                                                            }
                                                        }
                                                            className="absolute bottom-2 right-2 text-gray-400 hover:text-pink-500"
                                                        >
                                                            <Heart size={16} />
                                                        </button>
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
                                                                        onClick={() => setSnapPopupIndex(null)}
                                                                        className="px-2 py-1 text-xs bg-gray-200 rounded hover:bg-gray-300"
                                                                    >
                                                                        Cancel
                                                                    </button>
                                                                    <button
                                                                        onClick={async () => {
                                                                            await saveSnap(index, snapName, snapDesc);
                                                                            setSnapPopupIndex(null);
                                                                        }}
                                                                        className="px-2 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700"
                                                                    >
                                                                        OK
                                                                    </button>
                                                                </div>
                                                            </div>
                                                        )}

                                                        <button
                                                            onClick={() => deleteStepClick(index)}
                                                            className="absolute top-2 right-2 text-gray-400 hover:text-red-500"
                                                        >
                                                            <Trash2 size={16} />
                                                        </button>

                                                        {/* Step Info */}
                                                        <div className="text-sm font-semibold mb-2">Step {index + 1}</div>

                                                        <div className={`text-xs text-gray-500 ${changed('joints') ? 'font-bold' : ''}`}>
                                                            Joints: [{Array.isArray(step.joints) ? step.joints.map(j => j?.toFixed(0)).join(', ') : 'N/A'}]
                                                        </div>

                                                        <div className={`text-xs text-gray-500 ${changed('lift') ? 'font-bold' : ''}`}>
                                                            Lift: {typeof step.lift === 'number' ? step.lift.toFixed(2) : 'N/A'}
                                                        </div>

                                                        <div className={`text-xs text-gray-500 ${changed('carriage') ? 'font-bold' : ''}`}>
                                                            Carriage: {typeof step.carriage === 'number' ? step.carriage.toFixed(2) : 'N/A'}
                                                        </div>

                                                        <div className={`text-xs text-gray-500 ${changed('gripper') ? 'font-bold' : ''}`}>
                                                            Gripper: {typeof step.gripper === 'number' ? step.gripper.toFixed(2) : 'N/A'}
                                                        </div>

                                                        {/* ➕ Plus Button & Menu */}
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
                                                                                insertStep(index + 1);
                                                                                setMenuOpenIndex(null);
                                                                            }}
                                                                            className="block w-full px-4 py-2 text-sm hover:bg-gray-100"
                                                                        >
                                                                            Insert Current
                                                                        </button>
                                                                        <button
                                                                            onClick={async () => {
                                                                                const snapList = await listSnaps();
                                                                                setSnapList(snapList);
                                                                            }}
                                                                            className="block w-full px-4 py-2 text-sm hover:bg-gray-100"
                                                                        >
                                                                            Insert Fav
                                                                        </button>
                                                                    </div>,
                                                                    document.getElementById("portal-root")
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

                {/* Right: Form Controls */}
                <div className='flex flex-col w-full max-w-md gap-4'>
                    <div className='grid grid-cols-5 gap-2'>
                        <button onClick={async () => {await newRoutine()}} className='p-2  bg-emerald-600 text-white rounded'>New</button>
                        <button onClick={loadClick} className='p-2 bg-purple-600 text-white rounded'>Load</button>
                        <button disabled={routineID===""} onClick={async () => {await copyRoutine()}} className='p-2 bg-amber-500 text-white rounded'>Copy</button>
                        <button disabled={routineID===""} onClick={async () => {await saveRoutine()}} className='p-2 bg-blue-500 text-white rounded'>Save</button>
                        <button disabled={routineID===""} onClick={deleteRoutineClick} className='p-2 bg-red-700 text-white rounded'>Delete</button>
                    </div>
                    <div className='flex flex-col'>
                        <label className='text-sm font-semibold'>ID</label>
                        <input
                            type='text'
                            value={routineID}
                            readOnly
                            className='p-2 border border-gray-300 rounded bg-gray-100'
                        />
                    </div>

                    <div className='flex flex-col'>
                        <label className='text-sm font-semibold'>Routine Name</label>
                        <input
                            type='text'
                            value={routineName}
                            onChange={(e) => setRoutineName(e.target.value)}
                            className='p-2 border border-gray-300 rounded'
                        />
                    </div>

                    <div className='flex flex-col'>
                        <label className='text-sm font-semibold'>Description</label>
                        <textarea
                            value={description}
                            onChange={(e) => setDescription(e.target.value)}
                            className='p-2 border border-gray-300 rounded resize-none'
                            rows={3}
                        />
                    </div>

                    <div className='flex flex-col'>
                        <label className='text-sm font-semibold'>Creator</label>
                        <input
                            type='text'
                            value={creator}
                            onChange={(e) => setCreator(e.target.value)}
                            className='p-2 border border-gray-300 rounded'
                        />
                    </div>

                    <button onClick={async() => {await addNewStep()}} className='p-2 bg-black text-white rounded'>Add Step</button>
                    {/* Slider Control */}
                    <div className="flex flex-col items-center mt-4">
                        <label className="text-sm font-semibold mb-1">&#8592; Open - Gripper - Close &#8594;</label>
                        <input

                            type="range"
                            min="-100"
                            max="100"
                            step="1"
                            value={sliderValue}
                            onChange={(e) => {
                            if (!isResetting.current) {
                                setSliderValue(parseInt(e.target.value, 10));
                            }
                        }}
                            onMouseDown={(e) => {
                                const intervalId = setInterval(async () => {
                                    const direction = parseInt(e.target.value, 10);
                                    // console.log(direction)
                                    if (Math.abs(direction) > 10) await moveSlider(direction);
                                }, 500);

                                const cleanup = () => {
                                    clearInterval(intervalId);
                                    isResetting.current = true;
                                    setSliderValue(0)
                                    setTimeout(() => {
                                        isResetting.current = false;
                                    }, 10);
                                     // reset slider
                                    console.log("cleanup")
                                    document.removeEventListener('mouseup', cleanup);
                                    document.removeEventListener('touchend', cleanup);
                                };

                                document.addEventListener('mouseup', cleanup);
                                document.addEventListener('touchend', cleanup);
                            }}
                            className="w-full"
                        />
                    </div>

                </div>
            </div>

            {routineList && (
                <div className="fixed inset-0 bg-black bg-opacity-40 backdrop-blur-sm flex justify-center items-center z-50">
                    <div className="bg-white p-6 rounded-xl shadow-xl w-full max-w-3xl max-h-[80vh] overflow-y-auto">
                        <h2 className="text-xl font-bold mb-4">Load Routine</h2>

                        <div className="space-y-2">
                            {Object.entries(routineList)
                                .sort((a, b) => new Date(b[1].create_date) - new Date(a[1].create_date)) // ⬅️ sort by date descending
                                .map(([id, entry]) => (
                                    <div
                                        key={id}
                                        className={`p-3 border rounded cursor-pointer hover:bg-gray-100 ${
                                            selectedRoutine === id ? "bg-blue-100 border-blue-400" : ""
                                        }`}
                                        onClick={() => {
                                            setSelectedRoutine(id);
                                            loadRoutine(id);
                                        }}
                                    >
                                        <div><strong>Name:</strong> {entry.name || "(unnamed)"}</div>
                                        <div><strong>Creator:</strong> {entry.creator || "-"}</div>
                                        <div><strong>Date:</strong> {entry.create_date}</div>
                                        <div><strong>Description:</strong> {entry.description || "-"}</div>
                                    </div>
                                ))}
                        </div>

                        <div className="sticky bottom-0 left-0 bg-white mt-6 pt-4 border-t flex justify-end gap-4">
                            <button
                                onClick={() => setRoutineList(null)}
                                className="px-4 py-2 bg-gray-300 rounded hover:bg-gray-400"
                            >
                                Cancel
                            </button>
                            <button
                                disabled={!selectedRoutine}
                                onClick={() => {
                                    getFromDB(selectedRoutine);
                                    setRoutineList(null);
                                }}
                                className="px-4 py-2 bg-blue-600 text-white rounded disabled:opacity-50"
                            >
                                Load Selected
                            </button>
                        </div>

                    </div>
                </div>
            )}

            {snapList && (
                <div className="fixed inset-0 bg-black bg-opacity-40 backdrop-blur-sm flex justify-center items-center z-50">
                    <div className="bg-white p-6 rounded-xl shadow-xl w-full max-w-3xl max-h-[80vh] overflow-y-auto">
                        <h2 className="text-xl font-bold mb-4">Load Snapshot</h2>

                        <div className="space-y-2">
                            {Object.entries(snapList)
                                .sort((a, b) => new Date(b[1].date) - new Date(a[1].date)) // ⬅️ sort by date descending
                                .map(([id, entry]) => (
                                    <div
                                        key={id}
                                        className={`p-3 border rounded cursor-pointer hover:bg-gray-100 ${
                                            selectedSnap === id ? "bg-blue-100 border-blue-400" : ""
                                        }`}
                                        onClick={() => setSelectedSnap(id)}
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
                                onClick={() => setSnapList(null)}
                                className="px-4 py-2 bg-gray-300 rounded hover:bg-gray-400"
                            >
                                Cancel
                            </button>
                            <button
                                disabled={!selectedSnap}
                                onClick={() => {
                                    insertStep(menuOpenIndex, selectedSnap);
                                    setSnapList(null);
                                    setMenuOpenIndex(null);
                                }}
                                className="px-4 py-2 bg-blue-600 text-white rounded disabled:opacity-50"
                            >
                                Add Selected
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </>
    );
};