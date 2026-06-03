import React from 'react';

export const ExecutionLog = ({ executionStatus, logMessages }) => {
    return (
        <div className="border p-4 rounded shadow bg-gray-100 relative">
            {/* Status Icon */}
            {executionStatus === 'loading' && (
                <div className="absolute top-2 right-2">
                    <div className="animate-spin rounded-full h-6 w-6 border-t-2 border-b-2 border-blue-500"></div>
                </div>
            )}
            {executionStatus === 'success' && (
                <div className="absolute top-2 right-2 text-green-500">
                    <svg
                        xmlns="http://www.w3.org/2000/svg"
                        className="h-6 w-6"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                    >
                        <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M5 13l4 4L19 7"
                        />
                    </svg>
                </div>
            )}
            {executionStatus === 'failure' && (
                <div className="absolute top-2 right-2 text-red-500">
                    <svg
                        xmlns="http://www.w3.org/2000/svg"
                        className="h-6 w-6"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                    >
                        <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M6 18L18 6M6 6l12 12"
                        />
                    </svg>
                </div>
            )}
            <h2 className="text-lg font-semibold mb-2">Execution Log</h2>
            <div className="text-sm text-gray-800">
                {logMessages.map((message, index) => (
                    <p key={index}>{message}</p>
                ))}
            </div>
        </div>
    );
};
