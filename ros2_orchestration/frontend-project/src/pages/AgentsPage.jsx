import React, { useRef } from 'react';
import { AgentListWithDetails } from '../components/AgentComponents/AgentListWithDetails';
import { ToolCreator } from '../components/ToolComponents/ToolCreator';

export const AgentsPage = () => {
    const agentListRef = useRef();

    const handleAgentSaved = () => {
        if (agentListRef.current) {
            agentListRef.current.refreshAgents(); // Trigger refresh in AgentListWithDetails
        }
    };

    const handleToolSaved = () => {
        if (agentListRef.current) {
            agentListRef.current.refreshTools(); // Trigger refresh in AgentListWithDetails
        }
    };

    return (
        <div className="p-6 min-h-screen">
            <h1 className="text-3xl font-bold mb-8 text-center">Agent Configuration</h1>
            {/* Agent List with Details */}
            <AgentListWithDetails agentListRef={agentListRef} handleAgentSaved={handleAgentSaved}/>
            <div className="mt-8">
                {/* Tool Creator */}
                <ToolCreator onToolSaved={handleToolSaved} />
            </div>
        </div>
    );
};
