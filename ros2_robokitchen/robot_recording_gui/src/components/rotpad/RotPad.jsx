import { useCallback, useState } from 'react';
import ControlPadLayout from '../controlpad/ControlPadLayout';
import PressButton from '../controlpad/PressButton';
import InfoHelp, { Kbd } from '../controlpad/InfoHelp';
import useComboKeyboard from '../../hooks/useComboKeyboard';
import { Rotate3D } from 'lucide-react';

export const RotPad = ({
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
        setActiveKey((prev) => (prev === key ? null : prev));
        onEnd?.(key);
    }, [onEnd]);

    const rules = [
        // --- R + Z: Rz with left/right (highest priority) ---
        { keys: ['r', 'z', 'arrowleft'], dir: 'rz+', priority: 30 },
        { keys: ['r', 'z', 'arrowright'], dir: 'rz-', priority: 30 },

        // --- R only: Rx with left/right; Ry with up/down ---
        { keys: ['r', 'arrowleft'], dir: 'rx+', when: (s) => !s.has('z'), priority: 20 },
        { keys: ['r', 'arrowright'], dir: 'rx-', when: (s) => !s.has('z'), priority: 20 },
        { keys: ['r', 'arrowup'], dir: 'ry+', when: (s) => !s.has('z'), priority: 20 },
        { keys: ['r', 'arrowdown'], dir: 'ry-', when: (s) => !s.has('z'), priority: 20 },
    ];

    const debug = (type, token, set) => {
        if (token === 'r') {
            // eslint-disable-next-line no-console
            console.log(type === 'down' ? '[MOD] R down (Rotation mode ON)' : '[MOD] R up (Rotation mode OFF)');
        }
        if (token === 'z') {
            const rHeld = set.has('r');
            // eslint-disable-next-line no-console
            if (type === 'down' && rHeld) console.log('[MOD] R+Z down (Z-rotation mode ON)');
            // eslint-disable-next-line no-console
            if (type === 'up') console.log('[MOD] R+Z up (Z-rotation mode OFF)');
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
                label="+Rz"
                onStart={start('rz+')}
                onEnd={end('rz+')}
                disabled={disabled}
                variant="neutral"
                size={buttonSize}
                active={activeKey === 'rz+'}
            />
            <PressButton
                direction="down"
                label="-Rz"
                onStart={start('rz-')}
                onEnd={end('rz-')}
                disabled={disabled}
                variant="neutral"
                size={buttonSize}
                active={activeKey === 'rz-'}
            />
        </>
    );

    const cross = (
        <div className="cp-modern-pad">
            <PressButton
                direction="up"
                label="+Ry"
                labelSide="bottom"
                onStart={start('ry+')}
                onEnd={end('ry+')}
                variant="neutral"
                disabled={disabled}
                size={buttonSize}
                active={activeKey === 'ry+'}
                className="cp-btn-center-top"
            />
            <div className="cp-btn-row">
                <PressButton
                    direction="left"
                    label="+Rx"
                    labelSide="right"
                    onStart={start('rx+')}
                    onEnd={end('rx+')}
                    disabled={disabled}
                    variant="neutral"
                    size={buttonSize}
                    active={activeKey === 'rx+'}
                />
                <PressButton
                    direction="right"
                    label="-Rx"
                    labelSide="left"
                    onStart={start('rx-')}
                    onEnd={end('rx-')}
                    disabled={disabled}
                    variant="neutral"
                    size={buttonSize}
                    active={activeKey === 'rx-'}
                />
            </div>
            <PressButton
                direction="down"
                label="-Ry"
                labelSide="top"
                onStart={start('ry-')}
                onEnd={end('ry-')}
                variant="neutral"
                disabled={disabled}
                size={buttonSize}
                active={activeKey === 'ry-'}
                className="cp-btn-center-bottom"
            />
        </div>
    );

    const help = (
        <InfoHelp
            title="Rotation controls"
            items={[
                <>Click the pad (or Tab) to focus it.</>,
                <>Hold <Kbd>R</Kbd> for rotation mode.</>,
                <>With <Kbd>R</Kbd> held: <strong>Rx</strong> = <Kbd>ArrowLeft</Kbd>/<Kbd>ArrowRight</Kbd>, <strong>Ry</strong> = <Kbd>ArrowUp</Kbd>/<Kbd>ArrowDown</Kbd>.</>,
                <>With <Kbd>R</Kbd> + <Kbd>Z</Kbd> held: <strong>Rz</strong> = <Kbd>ArrowLeft</Kbd>/<Kbd>ArrowRight</Kbd>; Up/Down disabled.</>,
                <>Press = start, release = stop. Console logs show <code>[MOD] R</code> and <code>[MOD] R+Z</code> changes.</>,
            ]}
        />
    );

    return (
        <ControlPadLayout
            padId="rot"
            buttonSize={buttonSize}
            fluid={fluid}
            minWidth={minWidth}
            className={className}
            style={style}
            title={'3D Rotation'}
            titleIcon={<Rotate3D className="w-5 h-5" aria-hidden="true" />}
            role="group"
            aria-label="Rotation control pad"
            help={help}
            topRow={topRow}
            cross={cross}
            {...bind}
        />
    );
};

export default RotPad;
