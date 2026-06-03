import { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react';

const PadFocusContext = createContext(null);

export const PadFocusProvider = ({ children }) => {
    const orderRef = useRef([]);                 // registration order of pad ids
    const registryRef = useRef(new Map());       // id -> React ref
    const [activePad, setActivePad] = useState(null);

    const registerPad = useCallback((id, ref) => {
        if (!id || !ref) return;
        if (!registryRef.current.has(id)) orderRef.current.push(id);
        registryRef.current.set(id, ref);
        // prune removed
        orderRef.current = orderRef.current.filter(x => registryRef.current.has(x));
    }, []);

    const cycleFocus = useCallback((delta = 1) => {
        const list = orderRef.current;
        if (!list.length) return;
        const idx = Math.max(0, list.indexOf(activePad));
        const next = list[(idx + (delta % list.length) + list.length) % list.length];
        setActivePad(next);
        const el = registryRef.current.get(next)?.current;
        el?.focus();
    }, [activePad]);

    const value = useMemo(() => ({ activePad, setActivePad, registerPad, cycleFocus }), [
        activePad, registerPad, cycleFocus,
    ]);

    return <PadFocusContext.Provider value={value}>{children}</PadFocusContext.Provider>;
};

export const usePadFocus = () => useContext(PadFocusContext) ?? {
    activePad: null, setActivePad: () => { }, registerPad: () => { }, cycleFocus: () => { },
};
