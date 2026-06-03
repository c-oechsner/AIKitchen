import { useCallback } from 'react';
import { useMovementPublisher } from './useMovementPublisher';
import {
    getLinearCommand,
    getRotationalCommand,
    isValidLinearDirection,
    isValidRotationalDirection
} from '../utils/movementMappings';

/**
 * Custom hook for handling robot movement commands
 * Provides high-level movement functions that map new UI directions to ROS commands
 */
export const useRobotMovement = (ros) => {
    const {
        publishLinearMovement,
        publishRotationalMovement,
        stopMovement,
        isLinearPublisherReady,
        isRotationalPublisherReady,
    } = useMovementPublisher(ros);

    // Handle linear movement start
    const startLinearMovement = useCallback((direction) => {
        if (!isValidLinearDirection(direction)) {
            console.warn('Invalid linear direction:', direction);
            return false;
        }

        const command = getLinearCommand(direction);
        return publishLinearMovement(command);
    }, [publishLinearMovement]);

    // Handle rotational movement start
    const startRotationalMovement = useCallback((direction) => {
        if (!isValidRotationalDirection(direction)) {
            console.warn('Invalid rotational direction:', direction);
            return false;
        }

        const command = getRotationalCommand(direction);
        return publishRotationalMovement(command);
    }, [publishRotationalMovement]);

    // Handle movement stop (both linear and rotational)
    const stopAllMovement = useCallback(() => {
        stopMovement();
    }, [stopMovement]);

    // Handle linear movement stop
    const stopLinearMovement = useCallback(() => {
        publishLinearMovement('');
    }, [publishLinearMovement]);

    // Handle rotational movement stop
    const stopRotationalMovement = useCallback(() => {
        publishRotationalMovement('');
    }, [publishRotationalMovement]);

    // Generic movement handler that determines type based on direction
    const handleMovementStart = useCallback((direction) => {
        if (isValidLinearDirection(direction)) {
            return startLinearMovement(direction);
        } else if (isValidRotationalDirection(direction)) {
            return startRotationalMovement(direction);
        } else {
            console.warn('Unknown movement direction:', direction);
            return false;
        }
    }, [startLinearMovement, startRotationalMovement]);

    // Generic movement stop handler
    const handleMovementEnd = useCallback((direction) => {
        if (isValidLinearDirection(direction)) {
            stopLinearMovement();
        } else if (isValidRotationalDirection(direction)) {
            stopRotationalMovement();
        } else {
            console.warn('Unknown movement direction for stop:', direction);
        }
    }, [stopLinearMovement, stopRotationalMovement]);

    return {
        // Direct movement functions
        startLinearMovement,
        startRotationalMovement,
        stopLinearMovement,
        stopRotationalMovement,
        stopAllMovement,

        // Generic handlers
        handleMovementStart,
        handleMovementEnd,

        // Publisher status
        isLinearPublisherReady,
        isRotationalPublisherReady,
        isReady: isLinearPublisherReady && isRotationalPublisherReady,

        // Raw publisher functions (for advanced use)
        publishLinearMovement,
        publishRotationalMovement,
    };
};

export default useRobotMovement;
