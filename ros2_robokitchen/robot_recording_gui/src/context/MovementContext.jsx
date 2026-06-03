import React, { createContext, useContext } from 'react';
import { useRobotMovement } from '../hooks/useRobotMovement';

/**
 * Context for robot movement functionality
 * Provides movement commands and status throughout the component tree
 */
const MovementContext = createContext(null);

/**
 * Provider component that wraps the application and provides movement functionality
 * @param {Object} props - Component props
 * @param {Object} props.ros - ROS connection object
 * @param {React.ReactNode} props.children - Child components
 */
export const MovementProvider = ({ ros, children }) => {
    const movement = useRobotMovement(ros);

    return (
        <MovementContext.Provider value={movement}>
            {children}
        </MovementContext.Provider>
    );
};

/**
 * Hook to access movement functionality from any component
 * Must be used within a MovementProvider
 * @returns {Object} Movement functions and status
 */
export const useMovement = () => {
    const context = useContext(MovementContext);

    if (!context) {
        throw new Error('useMovement must be used within a MovementProvider');
    }

    return context;
};

export default MovementProvider;
