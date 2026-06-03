import React, { useState } from 'react';
import { useRos } from './RosProvider';

export const Messenger = () => {
  const { topics, sendMessage } = useRos();
  const [ selectedTopic, setSelectedTopic ] = useState('');
  const [ input, setInput ] = useState('');

  return (<>
    <div className='flex items-center justify-center w-full md:w-2/3 lg:w-1/2'>
      <select
        className="p-2 rounded-md shadow-inner bg-stone-700 hover:bg-stone-600"
        value={selectedTopic}
        onChange={e => setSelectedTopic(e.target.value)}
      >
        {
          topics.map(({ topic }, i) => (
            <option key={i} value={topic}>{topic}</option>
          ))
        }
      </select>
      <input
        type="text"
        className="flex-1 p-2 mx-4 rounded-md shadow-inner bg-stone-700 focus:bg-white focus:text-black hover:bg-stone-600"
        placeholder="Enter message"
        value={input}
        onChange={e => setInput(e.target.value)}
      />
      <button
        className="px-8 py-2 font-bold text-black bg-yellow-500 rounded-md shadow-md hover:bg-yellow-400 hover:shadow-lg"
        onClick={() => { sendMessage(selectedTopic, input); setInput(''); }}
      >Send</button>
    </div>
  </>);
}