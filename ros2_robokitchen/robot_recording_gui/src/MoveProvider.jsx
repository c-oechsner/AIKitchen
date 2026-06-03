import React, { createContext, useContext, useRef, useEffect } from 'react';
import ROSLIB from 'roslib';

const MOVE_LIN = "/robot_teleop/pos";
const MOVE_ROT = "/robot_teleop/rot";

const MoveContext = createContext();

export const MoveProvider = ({ ros, children }) => {
  const publisherLinRef = useRef(null);
  const publisherRotRef = useRef(null);

  useEffect(() => {
    if (!ros) return;

    // Create publishers for linear and rotational movement
    publisherLinRef.current = new ROSLIB.Topic({
      ros: ros,
      name: MOVE_LIN,
      messageType: 'std_msgs/String'
    });

    publisherRotRef.current = new ROSLIB.Topic({
      ros: ros,
      name: MOVE_ROT,
      messageType: 'std_msgs/String'
    });

    return () => {
      // Cleanup publishers when component unmounts or ros changes
      if (publisherLinRef.current) {
        publisherLinRef.current.unadvertise();
        publisherLinRef.current = null;
      }
      if (publisherRotRef.current) {
        publisherRotRef.current.unadvertise();
        publisherRotRef.current = null;
      }
    };
  }, [ros]);

  // Function to publish linear movement commands
  const publishLinearMovement = (command) => {
    if (!publisherLinRef.current) {
      console.warn('Linear movement publisher not initialized');
      return;
    }

    const message = new ROSLIB.Message({
      data: command
    });

    publisherLinRef.current.publish(message);
    console.log('Published linear movement command:', command);
  };

  // Function to publish rotational movement commands
  const publishRotationalMovement = (command) => {
    if (!publisherRotRef.current) {
      console.warn('Rotational movement publisher not initialized');
      return;
    }

    const message = new ROSLIB.Message({
      data: command
    });

    publisherRotRef.current.publish(message);
    console.log('Published rotational movement command:', command);
  };

  // Convenience functions for linear movements
  const moveForward = () => publishLinearMovement('w');      // towards wall
  const moveBackward = () => publishLinearMovement('s');     // away from wall
  const moveLeft = () => publishLinearMovement('a');         // left (parallel to wall)
  const moveRight = () => publishLinearMovement('d');        // right (parallel to wall)
  const moveUp = () => publishLinearMovement('r');           // up
  const moveDown = () => publishLinearMovement('f');         // down

  // Convenience functions for rotational movements
  const pitchUp = () => publishRotationalMovement('u');      // pitch wrist up
  const pitchDown = () => publishRotationalMovement('j');    // pitch wrist down
  const yawLeft = () => publishRotationalMovement('k');      // yaw wrist counterclockwise
  const yawRight = () => publishRotationalMovement('h');     // yaw wrist clockwise
  const rollLeft = () => publishRotationalMovement('n');     // roll wrist counterclockwise
  const rollRight = () => publishRotationalMovement('m');    // roll wrist clockwise

  // Stop function - send empty string to stop movement
  const stopMovement = () => {
    publishLinearMovement('');
    publishRotationalMovement('');
  };

  const contextValue = {
    // Raw publishing functions
    publishLinearMovement,
    publishRotationalMovement,
    
    // Convenience movement functions
    moveForward,
    moveBackward,
    moveLeft,
    moveRight,
    moveUp,
    moveDown,
    
    // Convenience rotation functions
    pitchUp,
    pitchDown,
    yawLeft,
    yawRight,
    rollLeft,
    rollRight,
    
    // Stop function
    stopMovement,
    
    // Publisher availability
    isLinearPublisherReady: !!publisherLinRef.current,
    isRotationalPublisherReady: !!publisherRotRef.current,
  };

  return (
    <MoveContext.Provider value={contextValue}>
      {children}
    </MoveContext.Provider>
  );
};

export const useMove = () => {
  const context = useContext(MoveContext);
  if (!context) {
    throw new Error('useMove must be used within a MoveProvider');
  }
  return context;
};

export default MoveProvider;
