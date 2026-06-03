import React from 'react';
import ROSLIB from 'roslib';
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels';

import { ChatHistory } from "./ChatHistory";
import { MessageLog } from "./MessageLog";
import { StatusMap } from "./StatusMap";
import { RosProvider } from './RosProvider';
import { Messenger } from './Messenger';


export const App = () => {
  const ros = new ROSLIB.Ros({
    url: 'ws://10.163.18.107.:9090',
  });

  return (<>
    <RosProvider ros={ros}>
      <PanelGroup direction='horizontal' className='h-[calc(100vh-2rem)]'>
        <Panel defaultSize={10}>
          <StatusMap className='flex-1' />
        </Panel>
        <PanelResizeHandle />
        <Panel defaultSize={70}>
          <ChatHistory className='flex-[3]' />
        </Panel>
        <PanelResizeHandle />
        <Panel defaultSize={20}>
          <MessageLog className='flex-1' />
        </Panel>
      </PanelGroup>
      <footer className="flex items-center justify-center h-16 text-white bg-stone-500">
        <Messenger />
      </footer>
    </RosProvider>
  </>);
}

export default App;
