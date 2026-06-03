import React, { useState } from 'react';

import UNKNOWN from './icons/unknown.svg';
import AUDIO_GREY from './icons/audio.svg';
import AUDIO_GREEN from './icons/audio-active.svg';
import LIGHT_GREY from './icons/light.svg';
import LIGHT_GREEN from './icons/light-active.svg';
import ROBO_ARM from './icons/robo-arm.svg';
import ROBO_GREEN from './icons/robo-arm-active.svg';
import OVEN_GREY from './icons/oven.svg';
import OVEN_GREEN from './icons/oven-active.svg';

import classNames from 'classnames';
import { useRos } from './RosProvider';

const ICONS = {
  '/mic/1/status': { true: AUDIO_GREY, false: AUDIO_GREEN, 'default': AUDIO_GREY },
  '/homeassistant/light/robolab/status': { 'off': LIGHT_GREY, 'on': LIGHT_GREEN, 'default': LIGHT_GREY },
  '/homeassistant/switch/oven_power/status': { 'off': OVEN_GREY, 'on': OVEN_GREEN, 'default': OVEN_GREY },
}

const HUMAN_READABLE = {
  '/mic/1/status': 'Microphone 1',
  '/homeassistant/switch/oven_power/status': 'Oven',
  '/homeassistant/switch/coffee_maker_program_espresso/status': 'Espresso',
  '/homeassistant/switch/coffee_maker_power/status': 'Coffee Maker',
  '/elmo_ros/1/carriage/status': 'Carriage 1',
  '/elmo_ros/1/lift/status': 'Lift 1',
  '/elmo_ros/2/carriage/status': 'Carriage 2',
  '/elmo_ros/2/lift/status': 'Lift 2',
  '/homeassistant/light/robolab/status': 'Lights',
  '/homeassistant/status': 'Home Assistant',
}

const EXTRACT_STATUS = {
  '/homeassistant/light/robolab/status': (dict) => dict['state'],
  '/homeassistant/switch/coffee_maker_power/status': (dict) => dict['state'],
  '/homeassistant/switch/oven_power/status': (dict) => dict['state'],
  '/mic/1/status': (dict) => dict['muted'],
}


export const StatusMap = ({ className }) => {
  const { status } = useRos();
  // const handleClick = (event, key) => {
  //   event.preventDefault();

  //   const status = statusMap[key];

  //   if (isActive(key, status)) {
  //     setStatusMap({ ...statusMap, [key]: 'inactive' });
  //   } else {
  //     setStatusMap({ ...statusMap, [key]: ACTIVE_STATES[key] ? ACTIVE_STATES[key][0] : 'FORCE_ACTIVE' });
  //   }
  // };

  const getIcon = (key, value) => {
    const status = EXTRACT_STATUS[key] ? EXTRACT_STATUS[key](value) : value;
    return (ICONS[key] && (ICONS[key][status] || ICONS[key]['default'])) || UNKNOWN;
  };

  return <section className={className}>
    <div className='h-[calc(100vh_-_4rem)] p-2 overflow-x-visible overflow-y-auto shadow-lg'>
      <h3 className='mb-4 text-lg font-bold text-center'>System Status</h3>
      <ul className='grid grid-cols-[repeat(auto-fit,minmax(min-content,8rem))] gap-4 p-2 m-0 items-center justify-center'>
        {
          Object.entries(status).map(([key, value]) => (
            HUMAN_READABLE[key] &&
            <li key={key} className='mb-4 text-center'>
              <img src={getIcon(key, value)} alt={key} className={classNames('block mx-auto mb-2 rounded-full size-16')} />
              <span className='block font-bold'>{HUMAN_READABLE[key] || key}</span>
              <span className='block text-sm'>{ EXTRACT_STATUS[key] && EXTRACT_STATUS[key](value) }</span>
            </li>
          ))
        }
      </ul>
    </div>
  </section>
};