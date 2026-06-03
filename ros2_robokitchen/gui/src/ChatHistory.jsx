import { useEffect, useRef } from "react";
import { useRos } from "./RosProvider";

export const ChatHistory = ({ className }) => {
  const { chatHistory } = useRos();
  const chatWindowRef = useRef();

  // Scroll to bottom of chat window
  useEffect(() => {
    if (chatWindowRef.current) {
      // Scroll only if in the lowest 10% of the chat window
      const scrollBottom = chatWindowRef.current.scrollHeight - chatWindowRef.current.clientHeight;
      const scrollPosition = chatWindowRef.current.scrollTop;

      if (scrollPosition > scrollBottom * 0.9) {
        chatWindowRef.current.scrollTop = chatWindowRef.current.scrollHeight;
      }
    }
  }, [chatHistory]);

  return <section className={className}>
    <ul ref={chatWindowRef} className='py-4 px-2 md:px-12 lg:px-24 bg-stone-700 h-[calc(100vh_-_4rem)] overflow-auto'>
      {
        chatHistory.map(({ role, content, name, arguments: args }, i) => (<>
          {role === 'assistant' && <li key={i} className='mb-4 px-4 py-2 text-right bg-gray-300 border border-gray-200 max-w-[60%] ml-auto shadow-md rounded-2xl'>
            <span>{content}</span>
          </li>
          }

          {role === 'user' && <li key={i} className='mb-4 px-4 py-2 text-left bg-lmu-green text-white max-w-[60%] mr-auto shadow-md rounded-2xl'>
            <span>{content}</span>
          </li>}

          {role === 'tool' && <li key={i}>
            <details className='p-1 mb-4 font-mono text-white border opacity-50 rounded-2xl group bg-stone-800 open:opacity-100 border-stone-900'>
              <summary className="block text-center outline-none group-open:text-lmu-green">{name}</summary>
              <pre className="p-2 mx-2 mb-2 rounded-md shadow-inner bg-slate-700">{ JSON.stringify(args, null, 4) }</pre>
            </details>
          </li>}
        </>))
      }
    </ul>
  </section>
};