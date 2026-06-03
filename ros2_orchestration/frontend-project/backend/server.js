const express = require('express');
const bodyParser = require('body-parser');
const cors = require('cors');
const http = require('http');

const systemPromptsRoutes = require('./routes/systemPrompts');
const agentsRoutes = require('./routes/agents');
const toolsRoutes = require('./routes/tools');
const presetsRoutes = require('./routes/presets'); // Import the presets route
const {saveRoutes, wss} = require('./routes/saveToDisk'); // Import the presets route


const app = express();
const server = http.createServer(app);

// Attach WebSocket server to the HTTP server
server.on('upgrade', (request, socket, head) => {
    wss.handleUpgrade(request, socket, head, (ws) => {
        wss.emit('connection', ws, request);
    });
});

app.use(cors());
app.use(bodyParser.json());

// Route definitions
app.use('/api/presets', presetsRoutes);
app.use('/api/system-prompts', systemPromptsRoutes);
app.use('/api/agents', agentsRoutes);
app.use('/api/tools', toolsRoutes);
app.use('/api/save-to-disk', saveRoutes);



const PORT = process.argv.indexOf('--port') > -1 ? process.argv[process.argv.indexOf('--port')+1] : 5000;
const IP = process.argv.indexOf('--ip') > -1 ? process.argv[process.argv.indexOf('--ip')+1] : "10.163.18.109";
console.log(`Attempt to start server on http://${IP}:${PORT}`)
app.listen(PORT, IP, () => {
    console.log(`Server is running on http://${IP}:${PORT}`);
});
