import React, { useEffect } from 'react';
import { useRos } from './RosProvider';

const CARRIAGE_RECIPIENT_TOPIC = (roboId) => `/elmo/id${roboId}/carriage/position/set`;
const LIFT_RECIPIENT_TOPIC = (roboId) => `/elmo/id${roboId}/lift/position/set`;
const RAIL_WIDTH = 6;
const LIFT_MAX = 0.5;

export const RemoteControl = () => {
  const { sendMessage, positions, speeds, calibrateLift, calibrateCarriage, stopMovement, updateSpeed, isInactive } = useRos();
  const [selectedCarriage, setSelectedCarriage] = React.useState(1);
  const [safetyToggle, setSafetyToggle] = React.useState(false);

  const moveCarriage = (direction, distance) => {
    let selectedCarriageIndex = selectedCarriage - 1
    if (!positions[selectedCarriageIndex]) {
      console.warn('No position data for selected carriage');
      return;
    }
    switch (direction) {
      case 'up':
        sendMessage(LIFT_RECIPIENT_TOPIC(selectedCarriage), positions[selectedCarriageIndex].y - distance);
        break;
      case 'down':
        sendMessage(LIFT_RECIPIENT_TOPIC(selectedCarriage), positions[selectedCarriageIndex].y + distance);
        break;
      case 'left':
        sendMessage(CARRIAGE_RECIPIENT_TOPIC(selectedCarriage), positions[selectedCarriageIndex].x - distance);
        break;
      case 'right':
        sendMessage(CARRIAGE_RECIPIENT_TOPIC(selectedCarriage), positions[selectedCarriageIndex].x + distance);
        break;
      default:
        break;
    };
  };

  return (<>
    <header className='p-2 text-white bg-green-700'><h1>Remote Control</h1></header>
    <div className='flex flex-col p-4 bg-gray-50'>
      <div className='flex flex-row justify-between'>
        <div className='flex-1 m-2 bg-white rounded-lg shadow-md'>
          <h2 className='px-2 py-1 text-white bg-green-700 rounded-t-lg'>Current Position</h2>
          <div className='flex flex-col p-2'>
            <div className="flex flex-row justify-around">
              {
                positions.map((position, index) => (<>
                  <p
                    className={ ((selectedCarriage === index + 1) ? 'bg-green-600 text-white' : '') + " flex flex-col justify-start p-2 rounded-md" }
                    key={index}
                    onClick={() => setSelectedCarriage(index + 1)}
                  >
                    {isInactive[index] ? (
                      <>
                        <span style={{ color: "red" }}>Carriage {index + 1} ⚠:</span>
                        <span style={{ color: "gray" }}>X: {Number(position.x).toFixed(3)}</span>
                        <span style={{ color: "gray" }}>Y: {Number(position.y).toFixed(3)}</span>
                      </>
                    ) : (
                      <>
                      <span>Carriage {index + 1} ✅:</span>
                      <span>X: {Number(position.x).toFixed(3)}</span>
                      <span>Y: {Number(position.y).toFixed(3)}</span>
                      </>
                    )}
                    
                    
                  </p>
                </>))
              }
            </div>

            <div className='relative block w-full h-1 mt-4 mb-8 bg-black rounded-full'>
              {positions.map((position, index) => (
                <div
                  className='absolute top-0 left-0 block w-4 bg-green-500 rounded-b-full'
                  style={{
                    left: `${(position.x / RAIL_WIDTH) * 100}%`,
                    height: `${position.y / LIFT_MAX * 2.5}rem`,
                  }}
                ></div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className='flex flex-row justify-between'>
        <div className='flex-1 m-2 bg-white rounded-lg shadow-md'>
          <h2 className='px-2 py-1 text-white bg-green-700 rounded-t-lg'>Speed Control</h2>
          <div className="flex flex-row justify-around">
          {speeds.map((speed, index) => (
            (selectedCarriage == index + 1 && speed != null) && 
            <p key={index}>
              <span>Carriage: <input key={`speedx${index}`} id="speed_x" type='range' min='1' max='100' step='1' defaultValue={speed.x} onChange={(e) => updateSpeed(index + 1, 'carriage', e.target.value) } /></span>
              <span>Lift: <input key={`speedy${index}`} id="speed_y" type='range' min='1' max='100' step='1' defaultValue={speed.y} onChange={(e) => updateSpeed(index + 1, 'lift', e.target.value) } /></span>
            </p>
          ))}
          </div>
        </div>
      </div>

      <div className='w-[calc(100vw - 2rem)] md:w-[50vw] mx-auto'>
        <svg
          width="100%"
          height="100%"
          viewBox="0 0 123 123"
          xmlns="http://www.w3.org/2000/svg"
          style={{ fillRule: 'evenodd', clipRule: 'evenodd', strokeLinejoin: 'round', strokeMiterlimit: 2 }}
        >
          <path id="up-lg" onClick={() => moveCarriage('up', 0.1)} d="M29.104,28.624l-10.859,-10.859c11.101,-10.981 26.362,-17.765 43.195,-17.765c16.833,0 32.094,6.784 43.195,17.765l-10.859,10.859c-8.321,-8.201 -19.742,-13.264 -32.336,-13.264c-12.594,0 -24.015,5.063 -32.336,13.264Z" fill="#00b74f" />
          <path id="up-md" onClick={() => moveCarriage('up', 0.05)} d="M39.963,39.483l-10.859,-10.859c8.321,-8.201 19.742,-13.264 32.336,-13.264c12.594,0 24.015,5.063 32.336,13.264l-10.859,10.859c-5.541,-5.42 -13.122,-8.763 -21.477,-8.763c-8.355,0 -15.936,3.343 -21.477,8.763Z" fill="#009440" />
          <g id="up-sm"
            onClick={() => moveCarriage('up', 0.01)}>
            <path d="M59.31,58.83l-19.347,-19.347c5.541,-5.42 13.122,-8.763 21.477,-8.763l-6.087,6.087h3.957v22.023Zm2.13,-28.11c8.355,0 15.936,3.343 21.477,8.763L63.57,58.83V36.807h3.957l-6.087,-6.087Z" fill="#006d2f" />
            <path d="M59.298,36.84h-3.978l6.12,-6.12l6.12,6.12h-3.978v21.99h-4.284V36.84Z" fill="#009440" />
          </g>

          <path id="right-lg" onClick={() => moveCarriage('right', 1)} d="M94.256,29.104l10.859,-10.859c10.981,11.101 17.765,26.362 17.765,43.195c0,16.833 -6.784,32.094 -17.765,43.195l-10.859,-10.859c8.201,-8.321 13.264,-19.742 13.264,-32.336c0,-12.594 -5.063,-24.015 -13.264,-32.336Z" fill="#00b74f" />
          <g id="right-sm"
            onClick={() => moveCarriage('right', 0.01)}
          >
            <path d="M64.05,59.31l19.347,-19.347c5.42,5.541 8.763,13.122 8.763,21.477l-6.087,-6.087l0,3.957l-22.023,-0Zm28.11,2.13c0,8.355 -3.343,15.936 -8.763,21.477l-19.347,-19.347l22.023,0l0,3.957l6.087,-6.087Z" fill="#006d2f" />
            <path d="M86.04,59.298l0,-3.978l6.12,6.12l-6.12,6.12l0,-3.978l-21.99,-0l0,-4.284l21.99,0Z" fill='#009440' />
          </g>
          <path id="right-md" onClick={() => moveCarriage('right', 0.05)} d="M83.397,39.963l10.859,-10.859c8.201,8.321 13.264,19.742 13.264,32.336c0,12.594 -5.063,24.015 -13.264,32.336l-10.859,-10.859c5.42,-5.541 8.763,-13.122 8.763,-21.477c0,-8.355 -3.343,-15.936 -8.763,-21.477Z" fill="#009440" />

          <path id="down-lg"
            onClick={() => moveCarriage('down', 0.1)}
            d="M93.776,94.256l10.859,10.859c-11.101,10.981 -26.362,17.765 -43.195,17.765c-16.833,0 -32.094,-6.784 -43.195,-17.765l10.859,-10.859c8.321,8.201 19.742,13.264 32.336,13.264c12.594,0 24.015,-5.063 32.336,-13.264Z" fill="#00b74f" />
          <path id="down-md"
            onClick={() => moveCarriage('down', 0.05)}
          d="M82.917,83.397l10.859,10.859c-8.321,8.201 -19.742,13.264 -32.336,13.264c-12.594,0 -24.015,-5.063 -32.336,-13.264l10.859,-10.859c5.541,5.42 13.122,8.763 21.477,8.763c8.355,0 15.936,-3.343 21.477,-8.763Z" fill="#009440" />
          <g id="down-sm" onClick={() => moveCarriage('down', 0.01)} >
            <path d="M63.57,64.05l19.347,19.347c-5.541,5.42 -13.122,8.763 -21.477,8.763l6.087,-6.087l-3.957,0l0,-22.023Zm-2.13,28.11c-8.355,0 -15.936,-3.343 -21.477,-8.763l19.347,-19.347l-0,22.023l-3.957,0l6.087,6.087Z" fill="#006d2f" />
            <path d="M63.582,86.04l3.978,0l-6.12,6.12l-6.12,-6.12l3.978,0l0,-21.99l4.284,0l-0,21.99Z" fill="#009440" />
          </g>


          <path id="left-lg"
            onClick={() => moveCarriage('left', 1)}
            d="M28.624,93.776l-10.859,10.859c-10.981,-11.101 -17.765,-26.362 -17.765,-43.195c0,-16.833 6.784,-32.094 17.765,-43.195l10.859,10.859c-8.201,8.321 -13.264,19.742 -13.264,32.336c0,12.594 5.063,24.015 13.264,32.336Z" fill="#00b74f" />
          <path id="left-md"
            onClick={() => moveCarriage('left', 0.05)}
            d="M39.483,82.917l-10.859,10.859c-8.201,-8.321 -13.264,-19.742 -13.264,-32.336c0,-12.594 5.063,-24.015 13.264,-32.336l10.859,10.859c-5.42,5.541 -8.763,13.122 -8.763,21.477c0,8.355 3.343,15.936 8.763,21.477Z" fill="#009440" />
          <g id="left-sm"
            onClick={() => moveCarriage('left', 0.01)}
          >
            <path d="M58.83,63.57l-19.347,19.347c-5.42,-5.541 -8.763,-13.122 -8.763,-21.477l6.087,6.087l-0,-3.957l22.023,0Zm-28.11,-2.13c0,-8.355 3.343,-15.936 8.763,-21.477l19.347,19.347l-22.023,-0l-0,-3.957l-6.087,6.087Z" fill="#006d2f" />
            <path d="M36.84,63.582l0,3.978l-6.12,-6.12l6.12,-6.12l0,3.978l21.99,0l-0,4.284l-21.99,-0Z" fill="#009440" />
          </g>

        </svg>
      </div>


      <div className='flex flex-row content-start justify-start'>

        <details className='m-2 bg-white rounded-lg shadow-md'>
          <summary className='px-2 py-1 text-white bg-green-500 rounded-t-lg'>Calibrate Lift</summary>
          <div className='p-2'>
            <button className='block px-4 py-2 mt-2 text-white bg-green-500 rounded-full' onClick={() => calibrateLift(selectedCarriage, 1)}>Calibrate Lift</button>
          </div>
        </details>
        <details className='m-2 bg-white rounded-lg shadow-md'>
          <summary className='px-2 py-1 text-white bg-green-500 rounded-t-lg'>Calibrate Carriage</summary>
          <div className='p-2'>
            <label>Safety check<input type="checkbox" checked={safetyToggle} onChange={() => setSafetyToggle(!safetyToggle)} /></label>
            <button className='block px-4 py-2 mt-2 text-white bg-green-500 rounded-full' onClick={() => safetyToggle && calibrateCarriage(selectedCarriage, -1)}>Calibrate Carriage <span className='text-2xl font-bold [line-height:_.5rem]'>-</span></button>
            <button className='block px-4 py-2 mt-2 text-white bg-green-500 rounded-full' onClick={() => safetyToggle && calibrateCarriage(selectedCarriage, 1)}>Calibrate Carriage <span className='text-2xl font-bold [line-height:_.5rem]'>+</span></button>
          </div>
        </details>

      </div>

      <button className='px-2 py-4 mx-2 my-4 text-white bg-red-500 rounded-lg' onClick={() => stopMovement(selectedCarriage)}>Stop</button>

    </div>
  </>);
};