import React, { useEffect, useState } from 'react';
import { fetchAgents, deleteAgent, addAgent } from '../../services/api';

export const AgentList = () => {
  const [agents, setAgents] = useState([]);
  const [newAgentName, setNewAgentName] = useState('');
  const [newAgentPrompt, setNewAgentPrompt] = useState('');

  // Fetch agents on component mount
  useEffect(() => {
    const loadAgents = async () => {
      try {
        const data = await fetchAgents();
        setAgents(data);
      } catch (error) {
        console.error('Error fetching agents:', error);
      }
    };

    loadAgents();
  }, []);

  // Handle agent deletion
  const handleDeleteAgent = async (id) => {
    const confirmDelete = window.confirm('Are you sure you want to delete this agent?');
    if (!confirmDelete) {
      return; // Exit if the user cancels the confirmation
    }

    try {
      await deleteAgent(id);
      setAgents((prevAgents) => prevAgents.filter((agent) => agent.id !== id));
    } catch (error) {
      console.error('Error deleting agent:', error);
    }
  };

  // Handle adding a new agent
  const handleAddAgent = async () => {
    if (!newAgentName || !newAgentPrompt) {
      alert('Please provide both a name and a prompt for the new agent.');
      return;
    }

    // Check if the agent name already exists
    const existingAgent = agents.find((agent) => agent.name.toLowerCase() === newAgentName.toLowerCase());
    if (existingAgent) {
      const overwrite = window.confirm(
        `An agent with the name "${newAgentName}" already exists. Do you want to overwrite it?`
      );
      if (!overwrite) {
        return; // Exit if the user chooses not to overwrite
      }

      // Overwrite the existing agent
      try {
        const updatedAgent = { ...existingAgent, prompt: newAgentPrompt };
        await addAgent(updatedAgent); // Assuming `addAgent` handles updates as well
        setAgents((prevAgents) =>
          prevAgents.map((agent) => (agent.id === existingAgent.id ? updatedAgent : agent))
        );
        setNewAgentName('');
        setNewAgentPrompt('');
        return;
      } catch (error) {
        console.error('Error overwriting agent:', error);
        return;
      }
    }

    // Add a new agent
    try {
      const newAgent = await addAgent({ name: newAgentName, prompt: newAgentPrompt });
      setAgents((prevAgents) => [...prevAgents, newAgent]);
      setNewAgentName('');
      setNewAgentPrompt('');
    } catch (error) {
      console.error('Error adding agent:', error);
    }
  };

  return (
    <div className="mb-4">
      <h2 className="text-lg font-semibold">Agents</h2>
      <ul className="mt-2">
        {Array.isArray(agents) && agents.length > 0 ? (
          agents.map((agent) => (
            <li key={agent.id} className="border p-2 mb-2 flex justify-between items-center">
              <span>{agent.name}</span>
              <button
                onClick={() => handleDeleteAgent(agent.id)}
                className="bg-red-500 text-white px-2 py-1 rounded hover:bg-red-600 transition"
              >
                Delete
              </button>
            </li>
          ))
        ) : (
          <p className="text-gray-500">No agents available.</p>
        )}
      </ul>
      <div className="mt-4">
        <h3 className="text-lg font-semibold">Add New Agent</h3>
        <input
          type="text"
          placeholder="Agent Name"
          value={newAgentName}
          onChange={(e) => setNewAgentName(e.target.value)}
          className="p-2 border rounded w-full mb-2"
        />
        <textarea
          placeholder="Agent Prompt"
          value={newAgentPrompt}
          onChange={(e) => setNewAgentPrompt(e.target.value)}
          className="p-2 border rounded w-full mb-2"
        />
        <button
          onClick={handleAddAgent}
          className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 transition"
        >
          Add Agent
        </button>
      </div>
    </div>
  );
};
