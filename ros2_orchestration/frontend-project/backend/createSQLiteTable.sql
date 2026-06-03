-- Create the Presets table
CREATE TABLE Presets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    system_prompt_id INTEGER NOT NULL,
    FOREIGN KEY (system_prompt_id) REFERENCES SystemPrompt (id)
);

-- Create the Agents table
CREATE TABLE Agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    prompt TEXT
);

-- Create the Tools table
CREATE TABLE Tools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    source TEXT NOT NULL,
    code TEXT NOT NULL
);

-- Create the SystemPrompt table
CREATE TABLE SystemPrompt (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    prompt TEXT NOT NULL
);

-- Create the join table for Presets and Agents
CREATE TABLE PresetAgents (
    preset_id INTEGER NOT NULL,
    agent_id INTEGER NOT NULL,
    PRIMARY KEY (preset_id, agent_id),
    FOREIGN KEY (preset_id) REFERENCES Presets (id),
    FOREIGN KEY (agent_id) REFERENCES Agents (id)
);

-- Create the join table for Agents and Selected Tools
CREATE TABLE AgentSelectedTools (
    agent_id INTEGER NOT NULL,
    tool_id INTEGER NOT NULL,
    PRIMARY KEY (agent_id, tool_id),
    FOREIGN KEY (agent_id) REFERENCES Agents (id),
    FOREIGN KEY (tool_id) REFERENCES Tools (id)
);

-- Create the join table for Agents and Available Tools
CREATE TABLE AgentAvailableTools (
    agent_id INTEGER NOT NULL,
    tool_id INTEGER NOT NULL,
    PRIMARY KEY (agent_id, tool_id),
    FOREIGN KEY (agent_id) REFERENCES Agents (id),
    FOREIGN KEY (tool_id) REFERENCES Tools (id)
);
