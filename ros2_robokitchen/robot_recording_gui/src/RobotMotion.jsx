import React from 'react';
// import { Navigation } from './Navigation';
import { useMove } from './MoveProvider';

export const RobotMotion = () => {
  const {
    moveForward,
    moveBackward,
    moveLeft,
    moveRight,
    moveUp,
    moveDown,
    pitchUp,
    pitchDown,
    yawLeft,
    yawRight,
    rollLeft,
    rollRight,
    stopMovement,
    publishLinearMovement,
    publishRotationalMovement,
    isLinearPublisherReady,
    isRotationalPublisherReady
  } = useMove();

  const buttonStyle = {
    padding: '10px 20px',
    backgroundColor: '#007acc',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    cursor: 'pointer',
    margin: '5px',
    minWidth: '120px'
  };

  const stopButtonStyle = {
    ...buttonStyle,
    backgroundColor: '#dc3545'
  };

  const sectionStyle = {
    padding: '15px',
    border: '1px solid #ddd',
    borderRadius: '8px',
    backgroundColor: '#f9f9f9',
    marginBottom: '20px'
  };

  return (
    <div>
      {/* <Navigation /> */}
      <div style={{ padding: '0 20px', fontFamily: 'system-ui' }}>
        <h1>Robot Motion Control</h1>
        
        {/* Connection Status */}
        <div style={sectionStyle}>
          <h3>Connection Status</h3>
          <p>Linear Publisher: {isLinearPublisherReady ? '✅ Ready' : '❌ Not Ready'}</p>
          <p>Rotational Publisher: {isRotationalPublisherReady ? '✅ Ready' : '❌ Not Ready'}</p>
        </div>

        {/* Command Reference */}
        <div style={sectionStyle}>
          <h3>Command Reference</h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <div>
              <h4>Linear Movement:</h4>
              <ul style={{ margin: 0, paddingLeft: '20px' }}>
                <li><strong>W</strong> - Forward (towards wall)</li>
                <li><strong>S</strong> - Backward (away from wall)</li>
                <li><strong>A</strong> - Left (parallel to wall)</li>
                <li><strong>D</strong> - Right (parallel to wall)</li>
                <li><strong>R</strong> - Up</li>
                <li><strong>F</strong> - Down</li>
              </ul>
            </div>
            <div>
              <h4>Rotational Movement:</h4>
              <ul style={{ margin: 0, paddingLeft: '20px' }}>
                <li><strong>U</strong> - Pitch up</li>
                <li><strong>J</strong> - Pitch down</li>
                <li><strong>H</strong> - Yaw right (clockwise)</li>
                <li><strong>K</strong> - Yaw left (counterclockwise)</li>
                <li><strong>N</strong> - Roll left (counterclockwise)</li>
                <li><strong>M</strong> - Roll right (clockwise)</li>
              </ul>
            </div>
          </div>
        </div>

        {/* Linear Movement Controls */}
        <div style={sectionStyle}>
          <h3>Linear Movement</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '5px', maxWidth: '400px' }}>
            <div></div>
            <button style={buttonStyle} onClick={moveForward}>
              Forward (W)
            </button>
            <div></div>
            
            <button style={buttonStyle} onClick={moveLeft}>
              Left (A)
            </button>
            <button style={stopButtonStyle} onClick={stopMovement}>
              STOP
            </button>
            <button style={buttonStyle} onClick={moveRight}>
              Right (D)
            </button>
            
            <div></div>
            <button style={buttonStyle} onClick={moveBackward}>
              Backward (S)
            </button>
            <div></div>
            
            <button style={buttonStyle} onClick={moveUp}>
              Up (R)
            </button>
            <div></div>
            <button style={buttonStyle} onClick={moveDown}>
              Down (F)
            </button>
          </div>
        </div>

        {/* Rotational Movement Controls */}
        <div style={sectionStyle}>
          <h3>Rotational Movement</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '5px', maxWidth: '400px' }}>
            <div></div>
            <button style={buttonStyle} onClick={pitchUp}>
              Pitch Up (U)
            </button>
            <div></div>
            
            <button style={buttonStyle} onClick={yawRight}>
              Yaw Right (H)
            </button>
            <button style={stopButtonStyle} onClick={stopMovement}>
              STOP ROT
            </button>
            <button style={buttonStyle} onClick={yawLeft}>
              Yaw Left (K)
            </button>
            
            <div></div>
            <button style={buttonStyle} onClick={pitchDown}>
              Pitch Down (J)
            </button>
            <div></div>
            
            <button style={buttonStyle} onClick={rollLeft}>
              Roll Left (N)
            </button>
            <div></div>
            <button style={buttonStyle} onClick={rollRight}>
              Roll Right (M)
            </button>
          </div>
        </div>

        {/* Custom Movement */}
        <div style={sectionStyle}>
          <h3>Custom Movement Commands</h3>
          <div style={{ display: 'flex', gap: '20px', alignItems: 'center', flexWrap: 'wrap' }}>
            <div>
              <label>Linear Command: </label>
              <input 
                type="text" 
                placeholder="e.g. wasd, w, a" 
                id="lin-cmd" 
                style={{ width: '120px', margin: '2px', padding: '5px' }} 
                maxLength="6"
              />
              <button 
                style={buttonStyle} 
                onClick={() => {
                  const cmd = document.getElementById('lin-cmd').value;
                  if (cmd) publishLinearMovement(cmd);
                }}
              >
                Send Linear
              </button>
            </div>
            <div>
              <label>Rotational Command: </label>
              <input 
                type="text" 
                placeholder="e.g. uhjknm, u, h" 
                id="rot-cmd" 
                style={{ width: '120px', margin: '2px', padding: '5px' }} 
                maxLength="6"
              />
              <button 
                style={buttonStyle} 
                onClick={() => {
                  const cmd = document.getElementById('rot-cmd').value;
                  if (cmd) publishRotationalMovement(cmd);
                }}
              >
                Send Rotational
              </button>
            </div>
          </div>
          <p style={{ fontSize: '0.9em', color: '#666', marginTop: '10px' }}>
            You can combine multiple commands (e.g., "wd" for forward+right, "uk" for pitch up + yaw left)
          </p>
        </div>
      </div>
    </div>
  );
};

export default RobotMotion;
