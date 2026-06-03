// src/ControlProvider.jsx
import React from 'react';
import JogPad from './components/jogpad/JogPad';
import RotPad from './components/rotpad/RotPad';
import RecordPanel from './components/recordpanel/RecordPanel';
import { RosProvider } from './RosProvider';
import { MovementProvider, useMovement } from './context/MovementContext';

/**
 * Component that handles the actual control interface
 * Separated to allow use of movement hooks within the MovementProvider
 */
function ControlInterface({ ros, rosStatus }) {
    const { handleMovementStart, handleMovementEnd, isReady, isLinearPublisherReady, isRotationalPublisherReady } = useMovement();

    // Add debug logging to verify ROS connection in movement context
    React.useEffect(() => {
        console.log('ControlInterface - ROS Status:', rosStatus, 'Movement Ready:', isReady);
        console.log('  - Linear Publisher Ready:', isLinearPublisherReady);
        console.log('  - Rotational Publisher Ready:', isRotationalPublisherReady);
        console.log('  - ROS object:', !!ros);
    }, [rosStatus, isReady, isLinearPublisherReady, isRotationalPublisherReady, ros]);

    return (
        <div
            className="control-provider-grid"
            style={{
                width: '100%',
                height: '100vh',
                boxSizing: 'border-box',
                padding: 16,
                display: 'grid',
                gridTemplateColumns: 'minmax(200px, clamp(240px, 30vw, 400px)) 1fr',
                gridTemplateRows: '1fr 1fr',
                gap: 16,
                overflow: 'hidden',
            }}
        >
            {/* Left / top: Jog */}
            <div className="jog-container" style={{ gridColumn: '1', gridRow: '1', minHeight: 0 }}>
                <JogPad
                    fluid
                    style={{ width: '100%', height: '100%', minHeight: 0 }}
                    onStart={handleMovementStart}
                    onEnd={handleMovementEnd}
                    disabled={!isReady}
                />
            </div>

            {/* Left / bottom: Rot */}
            <div className="rot-container" style={{ gridColumn: '1', gridRow: '2', minHeight: 0 }}>
                <RotPad
                    fluid
                    style={{ width: '100%', height: '100%', minHeight: 0 }}
                    onStart={handleMovementStart}
                    onEnd={handleMovementEnd}
                    disabled={!isReady}
                />
            </div>

            {/* Right: Record Panel spanning both rows */}
            <div
                className="record-container"
                style={{
                    gridColumn: '2',
                    gridRow: '1 / span 2',
                    height: '100%',
                    width: '100%',
                    minHeight: 0,
                    overflow: "scroll",
                }}
            >
                {rosStatus === 'connected' && ros ? (
                    <RosProvider ros={ros}>
                        <RecordPanel
                            style={{
                                height: '100%',
                                width: '100%',
                                border: '1px solid #e5e7eb',
                                borderRadius: '8px',
                                backgroundColor: 'white'
                            }}
                        />
                    </RosProvider>
                ) : (
                    <div
                        className="cp-surface cp-rounded"
                        style={{
                            height: '100%',
                            width: '100%',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            backgroundColor: '#f3f4f6',
                            border: '1px solid #e5e7eb',
                            borderRadius: '8px',
                        }}
                    >
                        <div className="text-gray-500">
                            {rosStatus === 'connecting' ? 'Connecting to ROS...' : 'ROS Connection Failed'}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}

export function ControlProvider({ ros, rosStatus }) {
    // Wait for ROS connection to be ready
    if (rosStatus !== 'connected' || !ros) {
        return (
            <div
                className="control-provider-grid"
                style={{
                    width: '100%',
                    height: '100vh',
                    boxSizing: 'border-box',
                    padding: 16,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontFamily: 'system-ui'
                }}
            >
                <div style={{ textAlign: 'center' }}>
                    <div style={{ fontWeight: 600, marginBottom: 8 }}>
                        {rosStatus === 'connecting' ? 'Connecting to ROS...' : 'Cannot connect to ROS'}
                    </div>
                </div>
            </div>
        );
    }

    // Once connected, provide the same structure as the working routes
    return (
        <MovementProvider ros={ros}>
            <ControlInterface ros={ros} rosStatus={rosStatus} />
        </MovementProvider>
    );
}
