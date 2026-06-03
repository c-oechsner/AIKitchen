import { useRef, useCallback, useEffect, useState } from 'react';
import ROSLIB from 'roslib';

const MOVE_LIN = "/robot_teleop/pos";
const MOVE_ROT = "/robot_teleop/rot";

/**
 * Custom hook for handling ROS movement publishing
 * Provides a clean interface for linear and rotational movement commands
 */
export const useMovementPublisher = (ros) => {
    const publisherLinRef = useRef(null);
    const publisherRotRef = useRef(null);
    const [isLinearReady, setIsLinearReady] = useState(false);
    const [isRotationalReady, setIsRotationalReady] = useState(false);

    // Initialize publishers when ROS connection is available
    useEffect(() => {
        if (!ros) {
            // Clean up existing publishers if ROS disconnects
            if (publisherLinRef.current) {
                publisherLinRef.current.unadvertise();
                publisherLinRef.current = null;
            }
            if (publisherRotRef.current) {
                publisherRotRef.current.unadvertise();
                publisherRotRef.current = null;
            }
            setIsLinearReady(false);
            setIsRotationalReady(false);
            return;
        }

        // Reset ready states
        setIsLinearReady(false);
        setIsRotationalReady(false);

        // Create linear movement publisher
        publisherLinRef.current = new ROSLIB.Topic({
            ros: ros,
            name: MOVE_LIN,
            messageType: 'std_msgs/String'
        });

        // Create rotational movement publisher
        publisherRotRef.current = new ROSLIB.Topic({
            ros: ros,
            name: MOVE_ROT,
            messageType: 'std_msgs/String'
        });

        // Advertise the topics
        publisherLinRef.current.advertise();
        publisherRotRef.current.advertise();

        // Set ready immediately since we know ROS is connected and publishers are created
        // The 'advertised' event in ROSLIB is unreliable, but if ros is connected and 
        // publishers are created, they should work
        setIsLinearReady(true);
        setIsRotationalReady(true);

        console.log('Movement publishers created and set as ready');

        return () => {
            // Cleanup on unmount or ROS change
            if (publisherLinRef.current) {
                publisherLinRef.current.unadvertise();
                publisherLinRef.current = null;
            }
            if (publisherRotRef.current) {
                publisherRotRef.current.unadvertise();
                publisherRotRef.current = null;
            }
            setIsLinearReady(false);
            setIsRotationalReady(false);
        };
    }, [ros]);

    // Publish linear movement command
    const publishLinearMovement = useCallback((command) => {
        if (!publisherLinRef.current) {
            console.warn('Linear movement publisher not initialized');
            return false;
        }

        try {
            const message = new ROSLIB.Message({
                data: command
            });
            publisherLinRef.current.publish(message);
            console.log('Published linear movement command:', command);
            return true;
        } catch (error) {
            console.error('Failed to publish linear movement command:', error);
            return false;
        }
    }, []);

    // Publish rotational movement command
    const publishRotationalMovement = useCallback((command) => {
        if (!publisherRotRef.current) {
            console.warn('Rotational movement publisher not initialized');
            return false;
        }

        try {
            const message = new ROSLIB.Message({
                data: command
            });
            publisherRotRef.current.publish(message);
            console.log('Published rotational movement command:', command);
            return true;
        } catch (error) {
            console.error('Failed to publish rotational movement command:', error);
            return false;
        }
    }, []);

    // Stop all movement
    const stopMovement = useCallback(() => {
        publishLinearMovement('');
        publishRotationalMovement('');
    }, [publishLinearMovement, publishRotationalMovement]);

    return {
        publishLinearMovement,
        publishRotationalMovement,
        stopMovement,
        isLinearPublisherReady: isLinearReady,
        isRotationalPublisherReady: isRotationalReady,
    };
};

export default useMovementPublisher;
