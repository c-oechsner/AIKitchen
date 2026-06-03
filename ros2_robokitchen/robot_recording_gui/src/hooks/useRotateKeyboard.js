/** @typedef {import('../types/direction').Direction} Direction */
import useComboKeyboard from './useComboKeyboard';

/**
 * Rotation mapping:
 *  - Hold R: Arrows control Rx (L/R) and Ry (Up/Down)
 *  - Hold R + Z: Arrows L/R control Rz; Up/Down disabled
 *
 * @param {{ onStart?: (d: Direction)=>void, onEnd?: (d: Direction)=>void, preventDefault?: boolean }} [opts]
 * @returns {{ bind: { onKeyDown: Function, onKeyUp: Function, onBlur: Function }, activeDirection: (Direction|null), debug: Function }}
 */
export default function useRotateKeyboard({ onStart, onEnd, preventDefault = true } = {}) {
    const rules = [
        // --- R + Z: Rz with left/right (highest priority) ---
        { keys: ['r', 'z', 'arrowleft'], dir: 'rz+', priority: 30 },
        { keys: ['r', 'z', 'arrowright'], dir: 'rz-', priority: 30 },

        // --- R only: Rx with left/right; Ry with up/down ---
        { keys: ['r', 'arrowleft'], dir: 'rx+', when: (s) => !s.has('z'), priority: 20 },
        { keys: ['r', 'arrowright'], dir: 'rx-', when: (s) => !s.has('z'), priority: 20 },
        { keys: ['r', 'arrowup'], dir: 'ry+', when: (s) => !s.has('z'), priority: 20 },
        { keys: ['r', 'arrowdown'], dir: 'ry-', when: (s) => !s.has('z'), priority: 20 },

        // No rules for R+Z with ArrowUp/Down -> intentionally no action
    ];

    // Optional debug (surfaced for tests/devtools)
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
        onStart,
        onEnd,
        rules,
        preventDefault,
        onDebug: debug,
    });

    return { ...core, debug };
}
