import React, { useEffect, useState } from 'react';

export const RoslaunchConsole = () => {
    const [consoleMessages, setConsoleMessages] = useState([]);

    const addConsoleMessage = (message) => {
        setConsoleMessages((prevMessages) => [...prevMessages, message]);
    };

    useEffect(() => {
        const ws = new WebSocket('ws://127.0.0.1:9090');

        ws.onopen = () => {
            console.log('WebSocket connection established');
            addConsoleMessage('Connected to roslaunch output stream.');
        };

        ws.onerror = (error) => {
            console.error("WebSocket error", error);
            addConsoleMessage("WebSocket error");
        }

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'stdout') {
                addConsoleMessage(`stdout: ${data.message}`);
            } else if (data.type === 'stderr') {
                addConsoleMessage(`stderr: ${data.message}`);
            } else if (data.type === 'close') {
                addConsoleMessage(`Process closed: ${data.message}`);
            } else if (data.type === 'error') {
                addConsoleMessage(`Error: ${data.message}`);
            }
        };

        ws.onclose = () => {
            console.log('WebSocket connection closed');
            addConsoleMessage('Disconnected from roslaunch output stream.');
        };

        return () => {
            ws.close();
        };
    }, []);

    return (
        <div className="border p-4 rounded shadow mt-4">
            <h2 className="text-xl font-semibold mb-4">Roslaunch Console Output</h2>
            <div className="h-64 overflow-y-auto bg-gray-100 p-2 border rounded">
                {consoleMessages.map((msg, index) => (
                    <div key={index} className="text-sm font-mono">
                        {msg}
                    </div>
                ))}
            </div>
        </div>
    );
};
