import React, { useEffect, useRef, useState, useCallback } from 'react';
import ROSLIB from 'roslib';
import { RosProvider } from './RosProvider';
import { RemoteControl } from './RemoteControl';

const WS_URL = 'ws://10.163.18.109:9090';

export const App = () => {
  const [status, setStatus] = useState('connecting');
  const [message, setMessage] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const [ros, setRos] = useState(null);

  const startedRef = useRef(false); // avoid StrictMode double-start

  useEffect(() => {
    if (startedRef.current) return;
    startedRef.current = true;

    setStatus('connecting');
    setMessage(null);

    const r = new ROSLIB.Ros();
    setRos(r);

    const noopError = () => { }; // keep attached so EventEmitter never throws
    const onConnection = () => { setStatus('connected'); setMessage(null); };
    const onError = (e) => { setStatus('error'); setMessage((e && e.message) || 'Unable to reach rosbridge.'); };
    const onClose = () => { setStatus('error'); setMessage((prev) => prev || 'Connection closed.'); };

    r.on('error', noopError);     // permanent no-op
    r.on('connection', onConnection);
    r.on('error', onError);
    r.on('close', onClose);

    try { r.connect(WS_URL); } catch (e) { onError(e); }

    return () => {
      try { r.close(); } catch { }
      r.off('connection', onConnection);
      r.off('error', onError);
      r.off('close', onClose);
      startedRef.current = false;
    };
  }, [attempt]);

  const retry = useCallback(() => setAttempt(a => a + 1), []);

  if (status !== 'connected') {
    return (
      <div style={{ padding: 16, fontFamily: 'system-ui' }}>
        <div style={{ fontWeight: 600, marginBottom: 8 }}>
          {status === 'connecting' ? 'Connecting to rosbridge…' : 'Cannot connect to rosbridge'}
        </div>
        <div style={{ marginBottom: 12 }}>
          URL: <code>{WS_URL}</code>{message ? <> — {message}</> : null}
        </div>
        <button onClick={retry}>Retry connection</button>
      </div>
    );
  }

  return (
    <RosProvider ros={ros}>
      <RemoteControl />
    </RosProvider>
  );
};

export default App;
