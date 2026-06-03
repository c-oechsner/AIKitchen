// src/hooks/useRecord.js
import { useState, useEffect, useRef, useCallback } from 'react';
import { useRos } from '../RosProvider';

export const useRecord = () => {
    const {
        routineID, setId,
        creator, setCreator,
        description, setDescription,
        steps, setSteps,
        routineName, setRoutineName,
        addNewStep, getRoutines, deleteStep, moveStep,
        saveSnap, listSnaps, playStep, insertStep,
        newRoutine, loadRoutine, saveRoutine, copyRoutine, deleteRoutine, getFromDB,
        moveGripper
    } = useRos();

    // Modal states
    const [routineList, setRoutineList] = useState(null);
    const [selectedRoutine, setSelectedRoutine] = useState(null);
    const [snapList, setSnapList] = useState(null);
    const [menuOpenIndex, setMenuOpenIndex] = useState(null);
    const [selectedSnap, setSelectedSnap] = useState(null);

    // Snap saving states
    const [snapName, setSnapName] = useState("");
    const [snapDesc, setSnapDesc] = useState("");
    const [snapPopupIndex, setSnapPopupIndex] = useState(null);

    // Gripper control
    const [sliderValue, setSliderValue] = useState(0);
    const isResetting = useRef(false);
    const buttonRef = useRef(null);

    // Define closeAllModals early to avoid dependency issues
    const closeAllModals = useCallback(() => {
        setRoutineList(null);
        setSnapPopupIndex(null);
        setSnapList(null);
        setMenuOpenIndex(null);
        setSelectedRoutine(null);
        setSelectedSnap(null);
    }, []);

    // Keyboard handlers
    useEffect(() => {
        const handleEsc = (e) => {
            if (e.key === 'Escape') {
                closeAllModals();
            }
        };
        window.addEventListener('keydown', handleEsc);
        return () => window.removeEventListener('keydown', handleEsc);
    }, [closeAllModals]);

    useEffect(() => {
        const close = () => setMenuOpenIndex(null);
        window.addEventListener('click', close);
        return () => window.removeEventListener('click', close);
    }, []);

    // Action handlers
    const handleLoadClick = useCallback(async () => {
        const result = await getRoutines();
        setRoutineList(result);
    }, [getRoutines]);

    const handleDeleteRoutine = useCallback(async () => {
        const confirmed = window.confirm(`Delete routine ${routineName}?`);
        if (!confirmed) return;
        await deleteRoutine(routineID, false);
    }, [deleteRoutine, routineID, routineName]);

    const handleDeleteStep = useCallback(async (index) => {
        const confirmed = window.confirm(`Delete step ${index + 1}?`);
        if (!confirmed) return;
        await deleteStep(index);
    }, [deleteStep]);

    const handleSelectRoutine = useCallback((id) => {
        setSelectedRoutine(id);
        loadRoutine(id);
    }, [loadRoutine]);

    const handleLoadSelectedRoutine = useCallback(() => {
        if (selectedRoutine) {
            getFromDB(selectedRoutine);
            setRoutineList(null);
            setSelectedRoutine(null);
        }
    }, [selectedRoutine, getFromDB]);

    const handleSelectSnap = useCallback((id) => {
        setSelectedSnap(id);
    }, []);

    const handleLoadSelectedSnap = useCallback(() => {
        if (selectedSnap && menuOpenIndex !== null) {
            insertStep(menuOpenIndex, selectedSnap);
            setSnapList(null);
            setMenuOpenIndex(null);
            setSelectedSnap(null);
        }
    }, [selectedSnap, menuOpenIndex, insertStep]);

    const handleShowSnapList = useCallback(async () => {
        // menuOpenIndex is already set from when the plus button was clicked
        const snapList = await listSnaps();
        setSnapList(snapList);
    }, [listSnaps]);

    const handleSaveSnap = useCallback(async (index, name, description) => {
        await saveSnap(index, name, description);
        setSnapPopupIndex(null);
        setSnapName("");
        setSnapDesc("");
    }, [saveSnap]);

    const handleOpenSnapPopup = useCallback((index) => {
        setSnapPopupIndex(index);
        setSnapName("");
        setSnapDesc("");
    }, []);

    const handleGripperMove = useCallback(async (direction) => {
        await moveGripper(direction);
    }, [moveGripper]);

    const handleSliderChange = useCallback((value) => {
        if (!isResetting.current) {
            setSliderValue(parseInt(value, 10));
        }
    }, []);

    const handleSliderMouseDown = useCallback((event) => {
        const intervalId = setInterval(async () => {
            const direction = parseInt(event.target.value, 10);
            if (Math.abs(direction) > 10) await handleGripperMove(direction);
        }, 500);

        const cleanup = () => {
            clearInterval(intervalId);
            isResetting.current = true;
            setSliderValue(0);
            setTimeout(() => {
                isResetting.current = false;
            }, 10);
            document.removeEventListener('mouseup', cleanup);
            document.removeEventListener('touchend', cleanup);
        };

        document.addEventListener('mouseup', cleanup);
        document.addEventListener('touchend', cleanup);
    }, [handleGripperMove]);

    return {
        // Core state from ROS provider
        routineID,
        setId,
        creator,
        description,
        steps,
        setSteps,
        routineName,
        setCreator,
        setDescription,
        setRoutineName,

        // Modal states
        routineList,
        selectedRoutine,
        snapList,
        menuOpenIndex,
        selectedSnap,
        snapPopupIndex,

        // Snap form states
        snapName,
        setSnapName,
        snapDesc,
        setSnapDesc,
        setSnapPopupIndex,

        // Gripper states
        sliderValue,
        isResetting,
        buttonRef,

        // Core actions
        addNewStep,
        deleteStep: handleDeleteStep,
        playStep,
        moveStep,
        newRoutine,
        saveRoutine,
        copyRoutine,
        deleteRoutine: handleDeleteRoutine,
        insertStep,

        // Modal actions
        handleLoadClick,
        closeAllModals,
        handleSelectRoutine,
        handleLoadSelectedRoutine,
        handleSelectSnap,
        handleLoadSelectedSnap,
        handleShowSnapList,

        // Snap actions
        handleSaveSnap,
        handleOpenSnapPopup,

        // Gripper actions
        handleGripperMove,
        handleSliderChange,
        handleSliderMouseDown,

        // Refs
        setMenuOpenIndex
    };
};
