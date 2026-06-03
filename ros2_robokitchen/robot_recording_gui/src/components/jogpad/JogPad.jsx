import { useState, useCallback } from 'react';
import ControlPadLayout from '../controlpad/ControlPadLayout';
import PressButton from '../controlpad/PressButton';
import InfoHelp, { Kbd } from '../controlpad/InfoHelp';
import useComboKeyboard from '../../hooks/useComboKeyboard';
import { Move3D } from 'lucide-react';

export const JogPad = ({
    onStart,
    onEnd,
    disabled = false,
    buttonSize,
    fluid = false,
    minWidth = 420,
    style,
    className,
}) => {
    const [activeKey, setActiveKey] = useState(null);

    const start = useCallback((key) => () => {
        setActiveKey(key);
        onStart?.(key);
    }, [onStart]);

    const end = useCallback((key) => () => {
        // only clear if the same key ends (prevents races)
        setActiveKey((prev) => (prev === key ? null : prev));
        onEnd?.(key);
    }, [onEnd]);

    // Keyboard: Arrow keys; hold Z for Z-axis
    const rules = [
        // Z modified moves
        { keys: ['z', 'arrowup'], dir: 'up', priority: 10 },
        { keys: ['z', 'arrowdown'], dir: 'down', priority: 10 },

        // Plain XY (only when Z not held)
        { keys: ['arrowleft'], dir: 'left', when: (s) => !s.has('z') },
        { keys: ['arrowright'], dir: 'right', when: (s) => !s.has('z') },
        { keys: ['arrowup'], dir: 'forward', when: (s) => !s.has('z') },
        { keys: ['arrowdown'], dir: 'backward', when: (s) => !s.has('z') },
    ];

    const debug = (type, token) => {
        if (token === 'z') {
            // eslint-disable-next-line no-console
            console.log(type === 'down' ? '[MOD] Z down (Z-axis mode ON)' : '[MOD] Z up (Z-axis mode OFF)');
        }
    };

    const core = useComboKeyboard({
        onStart: (d) => {
            setActiveKey(d);
            onStart?.(d);
        },
        onEnd: (d) => {
            setActiveKey((prev) => (prev === d ? null : prev));
            onEnd?.(d);
        },
        rules,
        preventDefault: true,
        onDebug: debug,
    });

    const { bind } = core;

    const topRow = (
        <>
            <PressButton
                direction="up"
                label="Up"
                onStart={start('up')}
                onEnd={end('up')}
                disabled={disabled}
                variant="neutral"
                size={buttonSize}
                active={activeKey === 'up'}
            />
            <PressButton
                direction="down"
                label="Down"
                onStart={start('down')}
                onEnd={end('down')}
                disabled={disabled}
                variant="neutral"
                size={buttonSize}
                active={activeKey === 'down'}
            />
        </>
    );

    const cross = (
        <div className="cp-modern-pad">
            <PressButton
                direction="up"
                labelSide="bottom"
                label="Forward"
                variant="neutral"
                onStart={start('forward')}
                onEnd={end('forward')}
                disabled={disabled}
                size={buttonSize}
                active={activeKey === 'forward'}
                className="cp-btn-center-top"
            />
            <div className="cp-btn-row">
                <PressButton
                    direction="left"
                    labelSide="right"
                    label="Left"
                    variant="neutral"
                    onStart={start('left')}
                    onEnd={end('left')}
                    disabled={disabled}
                    size={buttonSize}
                    active={activeKey === 'left'}
                />
                <PressButton
                    direction="right"
                    labelSide="left"
                    variant="neutral"
                    label="Right"
                    onStart={start('right')}
                    onEnd={end('right')}
                    disabled={disabled}
                    size={buttonSize}
                    active={activeKey === 'right'}
                />
            </div>
            <PressButton
                direction="down"
                labelSide="top"
                variant="neutral"
                label="Backward"
                onStart={start('backward')}
                onEnd={end('backward')}
                disabled={disabled}
                size={buttonSize}
                active={activeKey === 'backward'}
                className="cp-btn-center-bottom"
            />
        </div>
    );

    const help = (
        <InfoHelp
            title="Jog controls"
            items={[
                <>Click the pad (or Tab) to focus it.</>,
                <>Move <strong>X / Y</strong>: <Kbd>ArrowUp</Kbd>, <Kbd>ArrowDown</Kbd>, <Kbd>ArrowLeft</Kbd>, <Kbd>ArrowRight</Kbd>.</>,
                <>Move <strong>Z</strong>: hold <Kbd>Z</Kbd> + <Kbd>ArrowUp</Kbd>/<Kbd>ArrowDown</Kbd>.</>,
                <>Press = start, release = stop. Console logs show <code>[MOD] Z down/up</code>.</>,
            ]}
        />
    );

    return (
        <ControlPadLayout
            padId="jog"
            buttonSize={buttonSize}
            fluid={fluid}
            minWidth={minWidth}
            className={className}
            style={style}
            title={'3D Movement'}
            titleIcon={<Move3D className="w-5 h-5" aria-hidden="true" />}
            role="group"
            aria-label="Jog control pad"
            help={help}
            topRow={topRow}
            cross={cross}
            {...bind}
        />
    );
};

// PropTypes removed to reduce runtime dependency; component preserves behavior via JS defaults

export default JogPad;
