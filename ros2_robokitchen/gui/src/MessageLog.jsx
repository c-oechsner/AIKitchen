import classNames from 'classnames';
import { useEffect, useRef } from 'react';
import { useRos } from './RosProvider';

const TOPIC_COLOR_MAP = {
  DEFAULT: 'bg-lmu-green',
  'mic': 'bg-blue-500',
  'camera': 'bg-red-500',
  'transcription': 'bg-yellow-500',
};

export const MessageLog = ({ className }) => {
  const { logHistory } = useRos();
  const messageListRef = useRef();

  useEffect(() => {
    if (messageListRef.current) {
      // Scroll only if in the lowest 10% of the container
      const scrollBottom = messageListRef.current.scrollHeight - messageListRef.current.clientHeight;
      const scrollPosition = messageListRef.current.scrollTop;

      if (scrollPosition > scrollBottom * 0.9) {
        messageListRef.current.scrollTop = messageListRef.current.scrollHeight;
      }
    }
  }, [ logHistory ]);

  const getColor = (topicStr) => TOPIC_COLOR_MAP[topicStr.split('/')[1]] || TOPIC_COLOR_MAP.DEFAULT;

  return <section className={className}>
    <div ref={messageListRef} className='p-2 bg-stone-800 h-[calc(100vh_-_4rem)] overflow-auto'>
      <ul>
        {
          logHistory && logHistory.slice(-50).map(({ topic, message }, i) => (
            <li key={i} className='max-w-full p-1 overflow-hidden font-mono text-nowrap overflow-ellipsis'>
              <span className={
                classNames(
                  'inline-block px-2 mr-2 rounded-full',
                  { [getColor(topic)]: true }
                )
              }>{topic}</span>
              <span className='text-neutral-300 '>{JSON.stringify(message).slice(0, 255)}</span>
            </li>
          ))
        }
      </ul>
    </div>
  </section>
};