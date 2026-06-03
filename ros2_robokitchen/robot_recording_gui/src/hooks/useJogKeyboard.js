/** @typedef {import('../types/direction').Direction} Direction */
import useComboKeyboard from './useComboKeyboard';

/**
 * @param {{ onStart?: (d: Direction)=>void, onEnd?: (d: Direction)=>void, preventDefault?: boolean }} [opts]
 * @returns {{ bind: { onKeyDown: Function, onKeyUp: Function, onBlur: Function }, activeDirection: (Direction|null), debug: Function }}
 */
export default function useJogKeyboard({ onStart, onEnd, preventDefault = true } = {}) {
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

    // Optional debug (surfaced for tests/devtools)
    const debug = (type, token) => {
        if (token === 'z') {
            // eslint-disable-next-line no-console
            console.log(type === 'down' ? '[MOD] Z down (Z-axis mode ON)' : '[MOD] Z up (Z-axis mode OFF)');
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
