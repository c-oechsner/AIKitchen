// src/components/recordpanel/GripperControl.jsx
import React from 'react';

export default function GripperControl({ recordState }) {
    const {
        sliderValue,
        handleSliderChange,
        handleSliderMouseDown
    } = recordState;

    return (
        <div className="gripper-control">
            <h4 className="text-md font-semibold mb-4">Gripper Control</h4>

            <div className="flex flex-col items-center">
                <label className="text-sm font-semibold mb-2">
                    ← Open - Gripper - Close →
                </label>
                <input
                    type="range"
                    min="-100"
                    max="100"
                    step="1"
                    value={sliderValue}
                    onChange={(e) => handleSliderChange(e.target.value)}
                    onMouseDown={(e) => handleSliderMouseDown(e)}
                    className="w-full"
                />
                <div className="text-xs text-gray-500 mt-1">
                    Current: {sliderValue}
                </div>
            </div>
        </div>
    );
}
