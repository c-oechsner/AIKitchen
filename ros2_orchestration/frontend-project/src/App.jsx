import React, { useState, useEffect } from 'react';
import ROSLIB from 'roslib';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';

// import { RosProvider } from './RosProvider';
import { SystemConfigurationPage } from './pages/SystemConfigurationPage';
import { AgentConfigWrapper } from './wrappers/AgentConfigWrapper';
import { Header } from './components/Shared/Header';
import { BASE_API_URL } from './constants.js';

export const App = () => {
   const ros = new ROSLIB.Ros({
   url: 'ws://10.163.18.109:9090',
//     url: 'ws://127.0.0.1:9090', // ssh -L 9090:<remote-ip>:9090 user@<remote-ip>
  });

  const navLinks = [
    { href: '/', label: 'System Configuration' },
    { href: '/agents', label: 'Agents' },
  ];

  // Shared state for agents
  const [agents, setAgents] = useState([]);

  useEffect(() => {
    // Fetch agents from the backend
    fetch(`${BASE_API_URL}/api/agents`)
      .then((res) => res.json())
      .then((data) => setAgents(data))
      .catch((err) => console.error('Error fetching agents:', err));
  }, []);



  return (
    <Router>
      {/* <RosProvider ros={ros}> */}
        <Header title="RoboKitchen" navLinks={navLinks} />
        <div className="bg-white min-h-screen flex justify-center items-center">
        <div className="w-11/12 max-w-5xl bg-white rounded-lg p-6">
        <Routes>

            <Route
                    path="/"
                    element={<SystemConfigurationPage agents={agents} setAgents={setAgents} />}
                />
                <Route
                    path="/agents"
                    element={<AgentConfigWrapper agents={agents} setAgents={setAgents} />}
                />

        </Routes>
        </div>
        </div>
      {/* </RosProvider> */}
    </Router>
  );
};

export default App;
