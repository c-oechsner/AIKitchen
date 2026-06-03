import React from 'react';

export const Button = ({ onClick, children, className }) => {
    return (
        <button
            onClick={onClick}
            className={`p-2 rounded ${className}`}
        >
            {children}
        </button>
    );
};
