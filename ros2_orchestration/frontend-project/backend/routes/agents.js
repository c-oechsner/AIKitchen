const express = require('express');
const db = require('../db');
const router = express.Router();

// Get all agents with their tools
router.get('/', async (req, res) => {
    try {
        const agents = await new Promise((resolve, reject) => {
            db.all('SELECT * FROM Agents', (err, rows) => {
                if (err) {
                    console.error('Error fetching agents from database:', err);
                    reject(err);
                } else {
                    resolve(rows);
                }
            });
        });

        // Fetch selected and available tools for each agent
        const agentsWithTools = await Promise.all(
            agents.map(async (agent) => {
                const selectedTools = await new Promise((resolve, reject) => {
                    db.all(
                        `SELECT Tools.id, Tools.name, Tools.source, Tools.code
                         FROM AgentSelectedTools
                         JOIN Tools ON AgentSelectedTools.tool_id = Tools.id
                         WHERE AgentSelectedTools.agent_id = ?`,
                        [agent.id],
                        (err, rows) => {
                            if (err) {
                                reject(err);
                            } else {
                                resolve(rows);
                            }
                        }
                    );
                });

                const availableTools = await new Promise((resolve, reject) => {
                    db.all(
                        `SELECT Tools.id, Tools.name, Tools.source, Tools.code
                         FROM AgentAvailableTools
                         JOIN Tools ON AgentAvailableTools.tool_id = Tools.id
                         WHERE AgentAvailableTools.agent_id = ?`,
                        [agent.id],
                        (err, rows) => {
                            if (err) {
                                reject(err);
                            } else {
                                resolve(rows);
                            }
                        }
                    );
                });

                return { ...agent, selectedTools, availableTools };
            })
        );

        res.json(agentsWithTools);
    } catch (err) {
        console.error('Error fetching agents:', err);
        res.status(500).json({ error: 'Failed to fetch agents' });
    }
});

// Get a specific agent and its tools
router.get('/:id', async (req, res) => {
    const { id } = req.params;
    try {
        const agent = await new Promise((resolve, reject) => {
            db.get('SELECT * FROM Agents WHERE id = ?', [id], (err, row) => {
                if (err) {
                    reject(err);
                } else {
                    resolve(row);
                }
            });
        });

        if (!agent) {
            return res.status(404).json({ error: 'Agent not found' });
        }

        const selectedTools = await new Promise((resolve, reject) => {
            db.all(
                `SELECT Tools.id, Tools.name, Tools.source, Tools.code
                 FROM AgentSelectedTools
                 JOIN Tools ON AgentSelectedTools.tool_id = Tools.id
                 WHERE AgentSelectedTools.agent_id = ?`,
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

        const availableTools = await new Promise((resolve, reject) => {
            db.all(
                `SELECT Tools.id, Tools.name, Tools.source, Tools.code
                 FROM AgentAvailableTools
                 JOIN Tools ON AgentAvailableTools.tool_id = Tools.id
                 WHERE AgentAvailableTools.agent_id = ?`,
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

        res.json({ ...agent, selectedTools, availableTools });
    } catch (err) {
        console.error('Error fetching agent:', err);
        res.status(500).json({ error: 'Failed to fetch agent' });
    }
});

// Add or update an agent
router.post('/', async (req, res) => {
    const { name, prompt, availableTools } = req.body;

    if (!name || !prompt) {
        return res.status(400).json({ error: 'Name and prompt are required.' });
    }

    try {
        // Insert the new agent into the database
        const result = await new Promise((resolve, reject) => {
            db.run(
                'INSERT INTO Agents (name, prompt) VALUES (?, ?)',
                [name, prompt],
                function (err) {
                    if (err) {
                        reject(err);
                    } else {
                        resolve({ id: this.lastID, name, prompt });
                    }
                }
            );
        });

        // Add available tools to the AgentAvailableTools table
        if (availableTools && availableTools.length > 0) {
            const insertTools = availableTools.map((toolId) => {
                return new Promise((resolve, reject) => {
                    db.run(
                        'INSERT INTO AgentAvailableTools (agent_id, tool_id) VALUES (?, ?)',
                        [result.id, toolId],
                        function (err) {
                            if (err) {
                                reject(err);
                            } else {
                                resolve();
                            }
                        }
                    );
                });
            });

            await Promise.all(insertTools);
        }

        // Return the new agent with empty selectedTools and the provided availableTools
        res.json({
            ...result,
            availableTools: availableTools || [],
            selectedTools: [],
        });
    } catch (err) {
        console.error('Error creating agent:', err);
        res.status(500).json({ error: 'Failed to create agent' });
    }
});

// Update an agent's details
router.put('/:id', async (req, res) => {
    const { id } = req.params;
    const { name, prompt } = req.body;

    if (!name && !prompt) {
        return res.status(400).json({ error: 'At least one of name or prompt must be provided.' });
    }

    try {
        // Update the agent's name and/or prompt in the database
        const result = await new Promise((resolve, reject) => {
            db.run(
                `UPDATE Agents SET
                    name = COALESCE(?, name),
                    prompt = COALESCE(?, prompt)
                 WHERE id = ?`,
                [name, prompt, id],
                function (err) {
                    if (err) {
                        reject(err);
                    } else {
                        resolve(this.changes); // `this.changes` indicates the number of rows affected
                    }
                }
            );
        });

        if (result === 0) {
            return res.status(404).json({ error: 'Agent not found' });
        }

        res.json({ message: 'Agent updated successfully' });
    } catch (err) {
        console.error('Error updating agent:', err);
        res.status(500).json({ error: 'Failed to update agent' });
    }
});

// Update tool selection for an agent
router.put('/:id/tools/selection', (req, res) => {
    const { id: agent_id } = req.params;
    const { tool_id, is_selected } = req.body;

    if (!tool_id || typeof is_selected !== 'boolean') {
        return res.status(400).json({ error: 'Invalid request data. tool_id and is_selected are required.' });
    }

    if (is_selected) {
        // Add the tool to AgentSelectedTools
        db.run(
            `INSERT OR IGNORE INTO AgentSelectedTools (agent_id, tool_id) VALUES (?, ?)`,
            [agent_id, tool_id],
            function (err) {
                if (err) {
                    console.error('Error adding tool to selected tools:', err);
                    res.status(500).json({ error: 'Failed to add tool to selected tools.' });
                    return;
                }

                res.json({ message: 'Tool added to selected tools successfully.' });
            }
        );
    } else {
        // Remove the tool from AgentSelectedTools
        db.run(
            `DELETE FROM AgentSelectedTools WHERE agent_id = ? AND tool_id = ?`,
            [agent_id, tool_id],
            function (err) {
                if (err) {
                    console.error('Error removing tool from selected tools:', err);
                    res.status(500).json({ error: 'Failed to remove tool from selected tools.' });
                    return;
                }

                res.json({ message: 'Tool removed from selected tools successfully.' });
            }
        );
    }
});

// Delete an agent
router.delete('/:id', async (req, res) => {
    const { id } = req.params;
    try {
        const result = await new Promise((resolve, reject) => {
            db.run('DELETE FROM Agents WHERE id = ?', [id], function (err) {
                if (err) {
                    reject(err);
                } else {
                    resolve(this.changes); // `this.changes` indicates the number of rows affected
                }
            });
        });

        if (result === 0) {
            return res.status(404).json({ error: 'Agent not found' });
        }

        res.json({ message: 'Agent deleted successfully' });
    } catch (err) {
        console.error('Error deleting agent:', err);
        res.status(500).json({ error: 'Failed to delete agent' });
    }
});

module.exports = router;
