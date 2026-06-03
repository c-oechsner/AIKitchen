// src/components/recordpanel/RecordPanel.jsx
import React from 'react';
import { useRecord } from '../../hooks/useRecord';
import { usePadFocus } from '../../context/PadFocusContext';
import StepList from './StepList';
import RoutineForm from './RoutineForm';
import GripperControl from './GripperControl';
import LoadRoutineModal from './LoadRoutineModal';
import LoadSnapModal from './LoadSnapModal';

export default function RecordPanel({
    style = {},
    className = '',
    onStart = () => { },
    onEnd = () => { }
}) {
    const { isFocused } = usePadFocus();
    const recordState = useRecord();

    const {
        // Core state
        routineID, routineName, description, creator, steps,
        // Modals
        routineList, snapList, snapPopupIndex,
        // Actions
        addNewStep, deleteStep, playStep, moveStep,
        newRoutine, loadRoutine, saveRoutine, copyRoutine, deleteRoutine,
        // Modal actions
        handleLoadClick, closeAllModals,
        // Step actions
        insertStep, saveSnap
    } = recordState;

    return (
        <div
            className={`record-panel ${className}`}
            style={{
                display: 'flex',
                flexDirection: 'column',
                height: '100%',
                overflow: 'hidden',
                backgroundColor: '#f9fafb',
                ...style
            }}
        >
            {/* Header */}
            <div className="record-panel-header p-3 text-white bg-green-700">
                <h2 className="text-lg font-semibold">Robot Record Control</h2>
            </div>

            {/* Main content */}
            <div className="record-panel-content flex-1 flex flex-col overflow-hidden">
                {/* Steps section */}
                <div className="steps-section flex-1 overflow-hidden p-4">
                    <StepList
                        steps={steps}
                        onPlayStep={playStep}
                        onDeleteStep={deleteStep}
                        onMoveStep={moveStep}
                        onInsertStep={insertStep}
                        onSaveSnap={saveSnap}
                        snapPopupIndex={snapPopupIndex}
                        recordState={recordState}
                    />
                </div>

                {/* Form and controls section */}
                <div className="form-section flex-shrink-0 p-4 border-t bg-white">
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                        {/* Routine form */}
                        <div>
                            <RoutineForm
                                routineID={routineID}
                                routineName={routineName}
                                description={description}
                                creator={creator}
                                onNewRoutine={newRoutine}
                                onLoadClick={handleLoadClick}
                                onCopyRoutine={copyRoutine}
                                onSaveRoutine={saveRoutine}
                                onDeleteRoutine={deleteRoutine}
                                onAddStep={addNewStep}
                                recordState={recordState}
                            />
                        </div>

                        {/* Gripper control */}
                        <div>
                            <GripperControl recordState={recordState} />
                        </div>
                    </div>
                </div>
            </div>

            {/* Modals */}
            {routineList && (
                <LoadRoutineModal
                    routineList={routineList}
                    onClose={closeAllModals}
                    recordState={recordState}
                />
            )}

            {snapList && (
                <LoadSnapModal
                    snapList={snapList}
                    onClose={closeAllModals}
                    recordState={recordState}
                />
            )}
        </div>
    );
}
