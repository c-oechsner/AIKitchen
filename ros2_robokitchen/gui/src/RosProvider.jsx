import React, { useEffect, useState } from 'react';
import ROSLIB from 'roslib';

const TOPIC_BLACKLIST = [
  '/rosout',
  '/rosout_agg',
]

const TOPICS_WHITELIST = [
  '/mic/1/status',
  '/homeassistant/switch/oven_power/status',
  '/elmo_ros/1/carriage/status',
  '/elmo_ros/1/lift/status',
  '/elmo_ros/2/carriage/status',
  '/elmo_ros/2/lift/status',
  '/homeassistant/light/robolab/status',
];

const TRUNCTUATE_LENGTH = 100;

const StatusContext = React.createContext();

export const RosProvider = ({ children, ros }) => {
  const [ topics, setTopics ] = useState([ ]);
  const [ status, setStatus ] = useState({ });
  const [ logHistory, setLogHistory ] = useState([ ]);
  const [ chatHistory, setChatHistory ] = useState([ ]);
  const [ subscribers, setSubscribers ] = useState({ });

  const sendMessage = (topic, message) => {
    const publisher = new ROSLIB.Topic({
      ros: ros,
      name: topic,
      messageType: 'std_msgs/String',
    });

    const msg = new ROSLIB.Message({
      data: message,
    });

    publisher.publish(msg);
  };

  // Load topics
  useEffect(() => {
    ros.getTopics(({ topics, types }) => {
      const topicsWithType = topics.map((topic, i) => ({ topic, type: types[i] }));
      setTopics(topicsWithType);
    });
  }, [ ]);

  // When topics are available, subscribe
  useEffect(() => {
    topics.forEach(({ topic, type }, i) => {
      if (TOPICS_WHITELIST.length && !TOPICS_WHITELIST.includes(topic)) {
        return;
      }
      // if (TOPIC_BLACKLIST.includes(topic)) {
      //   return;
      // }

      if (subscribers[topic]) {
        return;
      }

      const subscriber = new ROSLIB.Topic({
        ros: ros,
        name: topic,
        messageType: type,
      });

      subscriber.subscribe((message) => {
        console.info(`%c${topic}`, 'display: inline-block; padding: .25rem .5rem; background: #009440; color: #FFFFFF', message);

        if (topic.endsWith('/status')) {
          try {
            const newState = JSON.parse(message.data);
            setStatus((status) => ({ ...status, [topic]: newState }));
          } catch (e) {
            console.error(e);
          }
        }

        // Chat and Log are trunctuated
        if (topic.endsWith('/conversation') || topic.endsWith('/chat')) {
          console.info(`%c${topic}`, 'display: inline-block; padding: .25rem .5rem; background: #009440; color: #FFFFFF', message);
          setChatHistory((msgs) => [ ...msgs.slice(-TRUNCTUATE_LENGTH), { topic, message: JSON.parse(message.data) } ]);
        }

        setLogHistory((msgs) => [ ...msgs.slice(-TRUNCTUATE_LENGTH), { topic, message } ]);
      });

      setLogHistory((msgs) => [ ...msgs, { topic, message: 'Subscribed' } ]);

      setSubscribers((subs) => ({ ...subs, [topic]: subscriber }));
    });
  }, [ topics ]);

  return (
    <StatusContext.Provider value={{ status, topics, logHistory, sendMessage, chatHistory }}>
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