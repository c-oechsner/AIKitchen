const express = require('express');
const db = require('../db');
const router = express.Router();

// Get all tools
router.get('/', async (req, res) => {
    try {
        const tools = await new Promise((resolve, reject) => {
            db.all('SELECT * FROM Tools', (err, rows) => {
                if (err) {
                    console.error('Error fetching tools from database:', err);
                    reject(err);
                } else {
                    resolve(rows);
                }
            });
        });

        res.json(tools);
    } catch (err) {
        console.error('Error fetching tools:', err);
        res.status(500).json({ error: 'Failed to fetch tools' });
    }
});

// Get a specific tool by ID
router.get('/:id', async (req, res) => {
    const { id } = req.params;

    try {
        const tool = await new Promise((resolve, reject) => {
            db.get('SELECT * FROM Tools WHERE id = ?', [id], (err, row) => {
                if (err) {
                    console.error('Error fetching tool from database:', err);
                    reject(err);
                } else {
                    resolve(row);
                }
            });
        });

        if (!tool) {
            return res.status(404).json({ error: 'Tool not found' });
        }

        res.json(tool);
    } catch (err) {
        console.error('Error fetching tool:', err);
        res.status(500).json({ error: 'Failed to fetch tool' });
    }
});


router.post('/', async (req, res) => {
    const { name, source, code } = req.body;

    if (!name || !source || !code) {
        return res.status(400).json({ error: 'Name, source, and code are required.' });
    }

    try {
        const result = await new Promise((resolve, reject) => {
            db.run(
                'INSERT INTO Tools (name, source, code) VALUES (?, ?, ?)',
                [name, source, code],
                function (err) {
                    if (err) {
                        console.error('Error creating tool:', err);
                        reject(err);
                    } else {
                        resolve({ id: this.lastID, name, source, code });
                    }
                }
            );
        });

        res.status(201).json(result);
    } catch (err) {
        console.error('Error creating tool:', err);
        res.status(500).json({ error: 'Failed to create tool' });
    }
});

// Update an existing tool
router.put('/:id', async (req, res) => {
    const { id } = req.params;
    const { name, source, code } = req.body;

    if (!name || !source || !code) {
        return res.status(400).json({ error: 'Name, source, and code are required.' });
    }

    try {
        const result = await new Promise((resolve, reject) => {
            db.run(
                'UPDATE Tools SET name = ?, source = ?, code = ? WHERE id = ?',
                [name, source, code, id],
                function (err) {
                    if (err) {
                        console.error('Error updating tool:', err);
                        reject(err);
                    } else {
                        resolve(this.changes); // `this.changes` indicates the number of rows affected
                    }
                }
            );
        });

        if (result === 0) {
            return res.status(404).json({ error: 'Tool not found' });
        }

        res.json({ id, name, source, code });
    } catch (err) {
        console.error('Error updating tool:', err);
        res.status(500).json({ error: 'Failed to update tool' });
    }
});

// Delete a tool
router.delete('/:id', async (req, res) => {
    const { id } = req.params;

    try {
        const result = await new Promise((resolve, reject) => {
            db.run('DELETE FROM Tools WHERE id = ?', [id], function (err) {
                if (err) {
                    console.error('Error deleting tool:', err);
                    reject(err);
                } else {
                    resolve(this.changes); // `this.changes` indicates the number of rows affected
                }
            });
        });

        if (result === 0) {
            return res.status(404).json({ error: 'Tool not found' });
        }

        res.json({ message: 'Tool deleted successfully.' });
    } catch (err) {
        console.error('Error deleting tool:', err);
        res.status(500).json({ error: 'Failed to delete tool' });
    }
});

module.exports = router;
