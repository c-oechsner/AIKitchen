import React from 'react';

export const AgentSelection = ({ agents, selectedAgents, handleAgentSelection }) => {
  return (
    <div>

      <ul>
        {agents.map((agent) => (
          <li key={agent.id} className="flex items-center mb-2">
            <input
              type="checkbox"
              checked={selectedAgents.includes(agent.id)}
              onChange={(e) => handleAgentSelection(agent.id, e.target.checked)}
              className="mr-2"
            />
            <span>{agent.name}</span>
          </li>
        ))}
      </ul>
    </div>
  );
};
