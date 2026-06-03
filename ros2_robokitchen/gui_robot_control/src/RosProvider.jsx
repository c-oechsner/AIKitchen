import React from 'react';
import ROSLIB from 'roslib';

const StatusContext = React.createContext();

export const RosProvider = ({ children, ros }) => {
  const [positions, setPositions] = React.useState([ { x: 0, y: 0 }, { x: 0, y:0 } ]);

  const [speeds, setSpeeds] = React.useState([ { x: 0, y: 0 }, { x: 0, y:0 } ]);

  const [isInactive, setIsInactive] = React.useState([true, true]);

  const updateSpeed = (selectedCarriage, element, speed) => {
    sendMessage(`/elmo/id${selectedCarriage}/${element}/speed/set`, speed / 100, 'std_msgs/Float32')
  };


  React.useEffect(() => {
    let timeouts = [null, null];

    const resetTimer = (index) => {
      setIsInactive((prev) => {
        const updated = [...prev];
        updated[index] = false; // Mark object as active
        return updated;
      });

      clearTimeout(timeouts[index]); // Clear previous timeout

      timeouts[index] = setTimeout(() => {
        setIsInactive((prev) => {
          const updated = [...prev];
          updated[index] = true; // No data → Mark object as inactive
          return updated;
        });
      }, 5000);
    };

    const x1Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id1/carriage/position/get`,
      messageType: 'std_msgs/Float32',
    });

    x1Listener.subscribe((message) => {
      setPositions((prevPos) => {
        prevPos[0].x = message.data;
        resetTimer(0);
        return prevPos.slice();
      }); 
    });

    const x2Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id2/carriage/position/get`,
      messageType: 'std_msgs/Float32',
    });

    x2Listener.subscribe((message) => {
      setPositions((prevPos) => {
        prevPos[1].x = message.data;
        resetTimer(1);
        return prevPos.slice();
      }); 
    });


    const y1Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id1/lift/position/get`,
      messageType: 'std_msgs/Float32',
    });

    y1Listener.subscribe((message) => {
      setPositions((prevPos) => {
        prevPos[0].y = message.data;
        return prevPos.slice();
      }); 
    });

    const y2Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id2/lift/position/get`,
      messageType: 'std_msgs/Float32',
    });

    y2Listener.subscribe((message) => {
      setPositions((prevPos) => {
        prevPos[1].y = message.data;
        return prevPos.slice();
      }); 
    });

    const speedX1Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id1/carriage/speed/get`,
      messageType: 'std_msgs/Float32',
    });

    speedX1Listener.subscribe((message) => {
      setSpeeds((prevSpeeds) => {
        prevSpeeds[0].x = parseFloat(message.data) * 100;
        return prevSpeeds.slice();
      }); 
    });

    const speedY1Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id1/lift/speed/get`,
      messageType: 'std_msgs/Float32',
    });

    speedY1Listener.subscribe((message) => {
      setSpeeds((prevSpeeds) => {
        prevSpeeds[0].y = parseFloat(message.data) * 100;
        return prevSpeeds.slice();
      }); 
    });


    const speedX2Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id2/carriage/speed/get`,
      messageType: 'std_msgs/Float32',
    });

    speedX2Listener.subscribe((message) => {
      setSpeeds((prevSpeeds) => {
        const newSpeed = parseFloat(message.data) * 100
        if (newSpeed != prevSpeeds[1].x){
          prevSpeeds[1].x = newSpeed
          return prevSpeeds.slice();
        }
        return prevSpeeds
      }); 
    });

    const speedY2Listener = new ROSLIB.Topic({
      ros: ros,
      name: `/elmo/id2/lift/speed/get`,
      messageType: 'std_msgs/Float32',
    });

    speedY2Listener.subscribe((message) => {
      setSpeeds((prevSpeeds) => {
        const newSpeed = parseFloat(message.data) * 100
        if (newSpeed != prevSpeeds[1].y){
          prevSpeeds[1].y = newSpeed
          return prevSpeeds.slice();
        }
        return prevSpeeds;
      }); 
      
    });

    return () => {
      x1Listener.unsubscribe();
      x2Listener.unsubscribe();
      y1Listener.unsubscribe();
      y2Listener.unsubscribe();
      speedX1Listener.unsubscribe();
      speedY1Listener.unsubscribe();
      speedX2Listener.unsubscribe();
      speedY2Listener.unsubscribe();
    };
  }, []);

  const sendMessage = (topic, messageRaw, type='std_msgs/Float32') => {
    const publisher = new ROSLIB.Topic({
      ros: ros,
      name: topic,
      messageType: type,
    });

    let message = { };
    switch (type) {
      case 'std_msgs/String':
        message = { data: messageRaw };
        break;
      case 'std_msgs/Empty':
        break;
      case 'std_msgs/Int32':
        message = { data: messageRaw }
        break;
      case 'std_msgs/Float32':
        message = { data: messageRaw }
        break;
      default:
        break;
    }
    const msg = new ROSLIB.Message(message);
    console.info("sendMessage", msg);
    publisher.publish(msg);
  };

  const calibrateCarriage = (selectedCarriage = 1, direction=1) => {
    if (direction !== 1 && direction !== -1) {
      throw new Error('Direction must be 1 or -1');
    }
    // if (carriageId < 1 || carriageId > NUM_OF_CARRIAGES) {
    //   throw new Error('Carriage ID must be between 1 and NUM_OF_CARRIAGES');
    // }

    sendMessage(`/elmo/id${selectedCarriage}/carriage/calibrate`, direction, 'std_msgs/Int32');
  }

  const calibrateLift = (selectedCarriage) => {
    // if (liftId < 1 || liftId > NUM_OF_CARRIAGES) {
    //   throw new Error('Lift ID must be between 1 and NUM_OF_CARRIAGES');
    // }
    // if (liftId < 1 || liftId > NUM_OF_CARRIAGES) {
    //   throw new Error('Lift ID must be between 1 and NUM_OF_CARRIAGES');
    // }
    sendMessage(`/elmo/id${selectedCarriage}/lift/calibrate`, 123, 'std_msgs/Int32');
  }

  const stopMovement = (selectedCarriage) => {
    sendMessage(`/elmo/id${selectedCarriage}/lift/stop`, {}, 'std_msgs/Empty');
    sendMessage(`/elmo/id${selectedCarriage}/carriage/stop`, {}, 'std_msgs/Empty');
  }

  return (
    <StatusContext.Provider value={{ sendMessage, positions, speeds, calibrateCarriage, calibrateLift, stopMovement, updateSpeed,isInactive }}>
      {children}
    </StatusContext.Provider>
  );
}

export const useRos = () => {
  const context = React.useContext(StatusContext);
  if (!context) {
    throw new Error('useStatus must be used within a StatusProvider');
  }
  return context;
}