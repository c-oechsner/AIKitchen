-- Clear existing data
DELETE FROM AgentAvailableTools;
DELETE FROM AgentSelectedTools;
DELETE FROM PresetAgents;
DELETE FROM Presets;
DELETE FROM Agents;
DELETE FROM Tools;
DELETE FROM SystemPrompt;

-- Reset auto-increment counters
DELETE FROM sqlite_sequence WHERE name IN ('AgentAvailableTools', 'AgentSelectedTools', 'PresetAgents', 'Presets', 'Agents', 'Tools', 'SystemPrompt');

-- Populate the SystemPrompt table
INSERT INTO SystemPrompt (id, name, prompt) VALUES
(1, 'Default Prompt', 'This is the default system prompt.'),
(2, 'Greeting Prompt', 'Hello! How can I assist you today?'),
(3, 'FirstPrompt', 'You are a helpful kitchen. You are the whole kitchen and have access to various capabilities provided as tools. You have access to functions to control smart appliances and a robot arm. IMPORTANT - obey the following rules: * your responses are always short and concise. * You directly speak to the user, so do not use emojis or enumerations. * You only use tools available, when suited to the user request. * Wait for the user to respond after every step. * DO NOT GENERATE JSON for your output!! * Do not state which tools you used. * After calling tools, briefly state what the result was.'),
(4, 'BasicKitchen', 'You are a helpful kitchen.');

-- Populate the Tools table
INSERT INTO Tools (id, name, source, code) VALUES
(1, 'toggle_light', 'homeassistant', 'toggle_light'),
(2, 'adjust_brightness', 'homeassistant', 'adjust_brightness'),
(3, 'adjust_color', 'homeassistant', 'adjust_color'),
(4, 'toggle_coffee_machine', 'homeassistant', 'toggle_coffee_machine'),
(5, 'make_espresso', 'homeassistant', 'make_espresso'),
(6, 'place_cup_to_coffee_machine', 'robot', 'place_cup_to_coffee_machine'),
(7, 'place_cup_from_coffeemachine_to_user', 'robot', 'place_cup_from_coffeemachine_to_user'),
(8, 'serve_juice', 'robot', 'serve_juice'),
(9, 'serve_water', 'robot', 'serve_water'),
(10, 'clean_surface', 'robot', 'clean_surface'),
(11, 'toggle_oven', 'homeassistant', 'toggle_oven'),
(12, 'speak', 'misc', 'speak');

-- Populate the Agents table
INSERT INTO Agents (id, name, prompt) VALUES
(2, 'CoffeeAgent', 'This is a prompt for managing coffee machine tasks.'),
(3, 'DrinkAgent', 'This is a prompt for serving drinks.'),
(4, 'CleanAgent', 'This is a prompt for cleaning surfaces.');

-- Populate the AgentSelectedTools table
INSERT INTO AgentSelectedTools (agent_id, tool_id) VALUES
(2, 4), -- CoffeeAgent: toggle_coffee_machine
(2, 5), -- CoffeeAgent: make_espresso
(2, 6), -- CoffeeAgent: place_cup_to_coffee_machine
(2, 7), -- CoffeeAgent: place_cup_from_coffeemachine_to_user
(3, 8), -- DrinkAgent: serve_juice
(3, 9), -- DrinkAgent: serve_water
(4, 10); -- CleanAgent: clean_surface

-- Populate the AgentAvailableTools table
INSERT INTO AgentAvailableTools (agent_id, tool_id) VALUES
(2, 4), -- CoffeeAgent: toggle_coffee_machine
(2, 5), -- CoffeeAgent: make_espresso
(2, 6), -- CoffeeAgent: place_cup_to_coffee_machine
(2, 7), -- CoffeeAgent: place_cup_from_coffeemachine_to_user
(3, 8), -- DrinkAgent: serve_juice
(3, 9), -- DrinkAgent: serve_water
(4, 10); -- CleanAgent: clean_surface

-- Populate the Presets table
INSERT INTO Presets (id, name, system_prompt_id) VALUES
(1, 'Default Preset', 1),
(2, 'Greeting Preset', 2),
(3, 'Kitchen Preset', 3);

-- Populate the PresetAgents table
INSERT INTO PresetAgents (preset_id, agent_id) VALUES
(1, 2), -- Default Preset: CoffeeAgent
(1, 3), -- Default Preset: DrinkAgent
(2, 4); -- Greeting Preset: CleanAgent
