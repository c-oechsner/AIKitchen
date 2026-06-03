const express = require('express');
const router = express.Router();
const db = require('../db');

// Get all system prompts
router.get('/', (req, res) => {
    db.all('SELECT * FROM SystemPrompt', [], (err, rows) => {
        if (err) {
            console.error('Error fetching system prompts:', err);
            res.status(500).json({ error: 'Failed to fetch system prompts.' });
            return;
        }
        res.json(rows);
    });
});

// Get a specific system prompt by ID
router.get('/:id', (req, res) => {
    const { id } = req.params;

    db.get('SELECT * FROM SystemPrompt WHERE id = ?', [id], (err, row) => {
        if (err) {
            console.error('Error fetching system prompt:', err);
            res.status(500).json({ error: 'Failed to fetch system prompt.' });
            return;
        }

        if (!row) {
            res.status(404).json({ error: 'System prompt not found.' });
            return;
        }

        res.json(row);
    });
});

// Create a new system prompt
router.post('/', (req, res) => {
    const { name, prompt } = req.body;

    if (!name || !prompt) {
        res.status(400).json({ error: 'Name and prompt are required.' });
        return;
    }

    db.run('INSERT INTO SystemPrompt (name, prompt) VALUES (?, ?)', [name, prompt], function (err) {
        if (err) {
            console.error('Error creating system prompt:', err);
            res.status(500).json({ error: 'Failed to create system prompt.' });
            return;
        }
        res.status(201).json({ id: this.lastID, name, prompt });
    });
});

// Update an existing system prompt
router.put('/:id', (req, res) => {
    const { id } = req.params;
    const { name, prompt } = req.body;

    if (!name || !prompt) {
        res.status(400).json({ error: 'Name and prompt are required.' });
        return;
    }

    db.run(
        'UPDATE SystemPrompt SET name = ?, prompt = ? WHERE id = ?',
        [name, prompt, id],
        function (err) {
            if (err) {
                console.error('Error updating system prompt:', err);
                res.status(500).json({ error: 'Failed to update system prompt.' });
                return;
            }

            if (this.changes === 0) {
                res.status(404).json({ error: 'System prompt not found.' });
                return;
            }

            res.json({ id, name, prompt });
        }
    );
});

// Delete a system prompt
router.delete('/:id', (req, res) => {
    const { id } = req.params;

    db.run('DELETE FROM SystemPrompt WHERE id = ?', [id], function (err) {
        if (err) {
            console.error('Error deleting system prompt:', err);
            res.status(500).json({ error: 'Failed to delete system prompt.' });
            return;
        }

        if (this.changes === 0) {
            res.status(404).json({ error: 'System prompt not found.' });
            return;
        }

        res.json({ message: 'System prompt deleted successfully.' });
    });
});

module.exports = router;
