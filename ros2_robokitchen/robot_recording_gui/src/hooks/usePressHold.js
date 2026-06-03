import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Press/hold interaction that calls onStart when the press begins
 * and onEnd when it ends (release/cancel/blur). Handles mouse, touch, pen,
 * and keyboard (Space/Enter). Ignores auto-repeat.
 */
export function usePressHold({ onStart, onEnd, disabled }) {
    const pressedRef = useRef(false);
    const [pressed, setPressed] = useState(false);

    const endPress = useCallback(() => {
        if (!pressedRef.current) return;
        pressedRef.current = false;
        setPressed(false);
        onEnd?.();
    }, [onEnd]);

    const startPress = useCallback(() => {
        if (disabled || pressedRef.current) return;
        pressedRef.current = true;
        setPressed(true);
        onStart?.();
    }, [disabled, onStart]);

    useEffect(() => {
        const handleUp = () => endPress();
        window.addEventListener('pointerup', handleUp);
        window.addEventListener('pointercancel', handleUp);
        return () => {
            window.removeEventListener('pointerup', handleUp);
            window.removeEventListener('pointercancel', handleUp);
        };
    }, [endPress]);

    const bind = {
        onPointerDown: (e) => {
            e.preventDefault();
            startPress();
        },
        onPointerUp: (e) => {
            e.preventDefault();
            endPress();
        },
        onKeyDown: (e) => {
            if (e.repeat) return;
            if (e.key === ' ' || e.key === 'Enter') {
                e.preventDefault();
                startPress();
            }
        },
        onKeyUp: (e) => {
            if (e.key === ' ' || e.key === 'Enter') {
                e.preventDefault();
                endPress();
            }
        },
    };

    return { pressed, startPress, endPress, bind };
}

export default usePressHold;
