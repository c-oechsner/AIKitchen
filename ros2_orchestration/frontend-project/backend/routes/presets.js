const express = require('express');
const db = require('../db');
const router = express.Router();

// Get all presets with their associated system prompts
router.get('/', async (req, res) => {
    try {
        const presets = await new Promise((resolve, reject) => {
            db.all(
                `SELECT Presets.id, Presets.name, SystemPrompt.id AS system_prompt_id, SystemPrompt.name AS system_prompt_name, SystemPrompt.prompt AS system_prompt_text
                 FROM Presets
                 JOIN SystemPrompt ON Presets.system_prompt_id = SystemPrompt.id`,
                (err, rows) => {
                    if (err) {
                        reject(err);
                    } else {
                        resolve(rows);
                    }
                }
            );
        });

        res.json(presets);
    } catch (err) {
        console.error('Error fetching presets:', err);
        res.status(500).json({ error: 'Failed to fetch presets' });
    }
});

// Create a new preset
router.post('/', async (req, res) => {
    const { name, system_prompt_id } = req.body;

    if (!name || !system_prompt_id) {
        return res.status(400).json({ error: 'Name and system_prompt_id are required.' });
    }

    try {
        const result = await new Promise((resolve, reject) => {
            db.run(
                'INSERT INTO Presets (name, system_prompt_id) VALUES (?, ?)',
                [name, system_prompt_id],
                function (err) {
                    if (err) {
                        reject(err);
                    } else {
                        resolve({ id: this.lastID, name, system_prompt_id });
                    }
                }
            );
        });

        res.status(201).json(result);
    } catch (err) {
        console.error('Error creating preset:', err);
        res.status(500).json({ error: 'Failed to create preset' });
    }
});

// Update a preset
router.put('/:id', async (req, res) => {
    const { id } = req.params;
    const { name, system_prompt_id } = req.body;

    console.log('Updating preset:', { id, name, system_prompt_id }); // Debug log

    if (!name || !system_prompt_id) {
        return res.status(400).json({ error: 'Name and system_prompt_id are required.' });
    }

    try {
        // Update the preset
        await new Promise((resolve, reject) => {
            db.run(
                'UPDATE Presets SET name = ?, system_prompt_id = ? WHERE id = ?',
                [name, system_prompt_id, id],
                function (err) {
                    if (err) {
                        reject(err);
                    } else {
                        resolve();
                    }
                }
            );
        });

        res.json({ id, name, system_prompt_id });
    } catch (err) {
        console.error('Error updating preset:', err);
        res.status(500).json({ error: 'Failed to update preset' });
    }
});

// Delete a preset
router.delete('/:id', async (req, res) => {
    const { id } = req.params;

    try {
        await new Promise((resolve, reject) => {
            db.run('DELETE FROM Presets WHERE id = ?', [id], function (err) {
                if (err) {
                    reject(err);
                } else {
                    resolve();
                }
            });
        });

        res.json({ message: 'Preset deleted successfully.' });
    } catch (err) {
        console.error('Error deleting preset:', err);
        res.status(500).json({ error: 'Failed to delete preset' });
    }
});

// Get details of a specific preset
router.get('/:id', async (req, res) => {
    const { id } = req.params;

    try {
        // Fetch the preset details
        const preset = await new Promise((resolve, reject) => {
            db.get(
                `SELECT Presets.id, Presets.name, SystemPrompt.id AS system_prompt_id, SystemPrompt.name AS system_prompt_name, SystemPrompt.prompt AS system_prompt_text
                 FROM Presets
                 JOIN SystemPrompt ON Presets.system_prompt_id = SystemPrompt.id
                 WHERE Presets.id = ?`,
                [id],
                (err, row) => {
                    if (err) {
                        reject(err);
                    } else {
                        resolve(row);
                    }
                }
            );
        });

        if (!preset) {
            return res.status(404).json({ error: 'Preset not found.' });
        }

        // Fetch the associated agents
        const agents = await new Promise((resolve, reject) => {
            db.all(
                `SELECT Agents.id, Agents.name, Agents.prompt
                 FROM PresetAgents
                 JOIN Agents ON PresetAgents.agent_id = Agents.id
                 WHERE PresetAgents.preset_id = ?`,
                [id],
                (err, rows) => {
                    if (err) {
                        reject(err);
                    } else {
                        resolve(rows);
                    }
                }
            );
        });

        res.json({ ...preset, agents });
    } catch (error) {
        console.error('Error fetching preset details:', error);
        res.status(500).json({ error: 'Failed to fetch preset details.' });
    }
});

// Update agents for a preset
router.put('/:id/agents', async (req, res) => {
    const { id } = req.params;
    const { agents } = req.body;

    if (!Array.isArray(agents)) {
        return res.status(400).json({ error: 'Agents must be an array.' });
    }

    try {
        // Remove existing agents for the preset
        await new Promise((resolve, reject) => {
            db.run('DELETE FROM PresetAgents WHERE preset_id = ?', [id], (err) => {
                if (err) {
                    reject(err);
                } else {
                    resolve();
                }
            });
        });

        // Add the new agents
        const insertAgents = agents.map((agentId) => {
            return new Promise((resolve, reject) => {
                db.run(
                    'INSERT OR IGNORE INTO PresetAgents (preset_id, agent_id) VALUES (?, ?)', // Use INSERT OR IGNORE to avoid duplicates
                    [id, agentId],
                    (err) => {
                        if (err) {
                            reject(err);
                        } else {
                            resolve();
                        }
                    }
                );
            });
        });

        await Promise.all(insertAgents);

        res.json({ message: 'Preset agents updated successfully.' });
    } catch (err) {
        console.error('Error updating preset agents:', err);
        res.status(500).json({ error: 'Failed to update preset agents' });
    }
});

// Route to fetch agents and tools for a specific preset
router.get('/:presetId/agents-tools', async (req, res) => {
    const { presetId } = req.params;

    try {
        // Query the database to get agents, tools, and their sources for the given preset ID
        const agentsAndTools = await new Promise((resolve, reject) => {
            db.all(
                `SELECT Agents.name AS agent_name, Tools.name AS tool_name, Tools.source AS tool_source
                 FROM PresetAgents
                 JOIN Agents ON PresetAgents.agent_id = Agents.id
                 JOIN AgentSelectedTools ON Agents.id = AgentSelectedTools.agent_id
                 JOIN Tools ON AgentSelectedTools.tool_id = Tools.id
                 WHERE PresetAgents.preset_id = ?`,
                [presetId],
                (err, rows) => {
                    if (err) {
                        reject(err);
                    } else {
                        resolve(rows);
                    }
                }
            );
        });

        // Transform the result into the desired format
        const selectedAgents = {};
        agentsAndTools.forEach(({ agent_name, tool_name, tool_source }) => {
            const fullyQualifiedTool = `${tool_source}.${tool_name}`;
            if (!selectedAgents[agent_name]) {
                selectedAgents[agent_name] = [];
            }
            selectedAgents[agent_name].push(fullyQualifiedTool);
        });

        res.json(selectedAgents);
    } catch (error) {
        console.error('Error fetching agents and tools:', error);
        res.status(500).json({ error: 'Failed to fetch agents and tools for the preset.' });
    }
});

module.exports = router;
