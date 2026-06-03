import { useRef, useState, useCallback } from 'react';

/**
 * Generic "key combos → direction" handler with improved sequential action handling.
 * Ensures only one action can be active at a time - new actions can only start
 * after the current action has completely ended (all keys released).
 * 
 * Rules: { keys: string[], dir: string, priority?: number, when?: (Set)=>boolean }
 * Tokens are normalized as:
 *  - arrows: 'arrowup','arrowdown','arrowleft','arrowright' (from e.code)
 *  - letters: 'a'..'z' (from e.key.toLowerCase())
 */
export default function useComboKeyboard({ onStart, onEnd, rules, preventDefault = true, onDebug } = {}) {
    const pressed = useRef(new Set());
    const [active, setActive] = useState(null);
    const hasActiveAction = useRef(false);

    const tokenFromEvent = (e) => {
        if (e.code.startsWith('Arrow')) return e.code.toLowerCase();
        const k = (e.key || '').toLowerCase();
        if (k.length === 1 && /[a-z0-9]/.test(k)) return k;
        if (k === ' ') return 'space';
        return null;
    };

    const pickDirection = useCallback(() => {
        const set = pressed.current;
        const matches = rules
            .filter(r => r.keys.every(k => set.has(k)) && (r.when ? r.when(set) : true))
            .sort((a, b) => (b.priority || 0) - (a.priority || 0));
        return matches[0]?.dir || null;
    }, [rules]);

    const setNext = useCallback((next) => {
        // If we already have an active action, only allow ending it
        // New actions can only start when no action is currently active
        if (hasActiveAction.current && next && next !== active) {
            return; // Block new action starts while another is active
        }

        if (next === active) return;

        if (active) {
            onEnd?.(active);
            hasActiveAction.current = false;
        }

        if (next) {
            onStart?.(next);
            hasActiveAction.current = true;
        }

        setActive(next);
    }, [active, onStart, onEnd]);

    const onKeyDown = useCallback((e) => {
        const t = tokenFromEvent(e);
        if (!t) return;
        if (e.repeat) return;
        if (preventDefault) e.preventDefault();
        pressed.current.add(t);
        onDebug?.('down', t, new Set(pressed.current));
        setNext(pickDirection());
    }, [pickDirection, setNext, preventDefault, onDebug]);

    const onKeyUp = useCallback((e) => {
        const t = tokenFromEvent(e);
        if (!t) return;
        if (preventDefault) e.preventDefault();
        pressed.current.delete(t);
        onDebug?.('up', t, new Set(pressed.current));

        // Check if we should end the current action
        const nextDirection = pickDirection();

        // If no keys match any direction anymore, end the current action
        if (!nextDirection && active) {
            onEnd?.(active);
            setActive(null);
            hasActiveAction.current = false;
        } else {
            // Otherwise update normally (but setNext will block new starts if needed)
            setNext(nextDirection);
        }
    }, [pickDirection, setNext, preventDefault, onDebug, active, onEnd]);

    const onBlur = useCallback(() => {
        pressed.current.clear();
        if (active) {
            onEnd?.(active);
            setActive(null);
            hasActiveAction.current = false;
        }
    }, [active, onEnd]);

    return { bind: { onKeyDown, onKeyUp, onBlur }, activeDirection: active };
}
