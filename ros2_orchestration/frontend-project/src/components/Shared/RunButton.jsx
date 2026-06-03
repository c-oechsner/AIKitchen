import React from 'react';

export const RunButton = ({ onClickMethod }) => {
  return (
    <div className="mt-4">
      <button
        className="bg-green-700 text-white w-full py-4 rounded text-lg font-semibold hover:bg-green-600 transition"
        onClick={onClickMethod}
      >
        Run
      </button>
    </div>
  );
};
