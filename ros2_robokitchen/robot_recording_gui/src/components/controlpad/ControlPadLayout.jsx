import { useEffect, useMemo, useRef, useLayoutEffect } from 'react';
// PropTypes removed to reduce runtime dependency
import { usePadFocus } from '../../context/PadFocusContext';

/**
 * ControlPadLayout (Tailwind-ed)
 * Focusable container with keyboard cycle:
 *  - F6 -> next pad, Shift+F6 -> previous pad
 */
const ControlPadLayout = ({
    buttonSize,
    fluid = false,
    minWidth = 300,
    gap,                // optional override; defaults to ~30% of buttonSize
    className,
    style,
    title,
    titleIcon,
    titleAriaLevel = 2,
    titleClassName,
    header,
    topRow,
    cross,
    footer,
    help,
    padId,             // 'jog' | 'rot' (required for focus indicator/cycling)
    ...containerProps
}) => {
    const rootRef = useRef(null);
    const { activePad, setActivePad, registerPad, cycleFocus } = usePadFocus();
    const isActive = activePad === padId;

    // Responsive sizing: observe this pad's container and set a CSS variable
    // `--cp-btn-size` so internal elements scale to the pad's dimensions.
    useLayoutEffect(() => {
        const el = rootRef.current;
        if (!el) return;

        // If caller provided an explicit buttonSize, do not override computed size.
        // We intentionally do NOT set --cp-gap here; CSS derives gap from --cp-btn-size.
        if (buttonSize) {
            el.style.setProperty('--cp-btn-size', `${buttonSize}px`);
            return;
        }

        const last = { size: null };
        let raf = 0;
        const applySizes = (size) => {
            // Only update if changed meaningfully to avoid ResizeObserver feedback loops
            if (last.size !== null && Math.abs(last.size - size) < 2) return;
            last.size = size;
            try {
                el.style.setProperty('--cp-btn-size', `${size}px`);
            } catch (e) {
                // Ignore possible DOM write errors during rapid layout changes
            }
        };

        const ro = new ResizeObserver((entries) => {
            for (const entry of entries) {
                const { width, height } = entry.contentRect;
                // More conservative sizing to prevent overflow
                const widthBased = width * 0.18;  // Reduced from 0.25
                const heightBased = height * 0.15; // Reduced from 0.20
                const candidate = Math.min(widthBased, heightBased);
                // Safer size range to ensure buttons fit
                const size = Math.round(Math.max(40, Math.min(85, candidate))); // More conservative range

                // schedule via RAF to avoid synchronous layout changes inside RO
                if (raf) cancelAnimationFrame(raf);
                raf = requestAnimationFrame(() => applySizes(size));
            }
        });

        ro.observe(el);

        // Initialize immediately with conservative sizing
        const rect = el.getBoundingClientRect();
        if (rect.width && rect.height) {
            const widthBased = rect.width * 0.18;
            const heightBased = rect.height * 0.15;
            const candidate = Math.min(widthBased, heightBased);
            const size = Math.round(Math.max(40, Math.min(85, candidate)));
            applySizes(size);
        }

        return () => {
            ro.disconnect();
            if (raf) cancelAnimationFrame(raf);
        };
    }, [buttonSize]);

    // register once
    useEffect(() => {
        if (padId) registerPad?.(padId, rootRef);
    }, [padId, registerPad]);

    // chain any external handlers from containerProps
    const {
        onKeyDown: onKeyDownProp,
        onFocus: onFocusProp,
        onClick: onClickProp,
        ...restProps
    } = containerProps;

    const handleFocus = (e) => {
        setActivePad?.(padId);
        onFocusProp?.(e);
    };

    const handleClick = (e) => {
        setActivePad?.(padId);
        onClickProp?.(e);
    };

    const handleKeyDown = (e) => {
        onKeyDownProp?.(e);
        if (e.defaultPrevented) return;

        // any keyboard action confirms this pad is active
        setActivePad?.(padId);

        // Cycle between pads: F6 forward, Shift+F6 backward
        if (e.key === 'F6') {
            e.preventDefault();
            cycleFocus?.(e.shiftKey ? -1 : +1);
        }
    };

    const rootClass = useMemo(() => ([
        'cp-surface cp-rounded relative select-none',
        'p-[var(--cp-space-lg)]',
        fluid ? 'w-full' : 'inline-block',
        // focus ring when active
        isActive ? 'ring-2 ring-sky-400/70 shadow-lg' : 'ring-0',
        'transition-shadow',
        className || '',
    ].join(' ')), [fluid, isActive, className]);

    // Only apply minWidth when the pad is not marked as fluid. Fluid pads should
    // be able to shrink to their container's size to avoid forcing scrollbars.
    const computedStyle = {
        ...style,
    };
    if (!fluid) computedStyle.minWidth = `${minWidth}px`;

    return (
        <div
            ref={rootRef}
            className={rootClass}
            style={computedStyle}
            data-active={isActive ? 'true' : 'false'}
            tabIndex={restProps.tabIndex ?? 0}
            onFocus={handleFocus}
            onClick={handleClick}
            onKeyDown={handleKeyDown}
            role={restProps.role}
            aria-label={restProps['aria-label']}
            {...restProps}
        >
            {help}

            {(title || titleIcon) ? (
                <div className="cp-header">
                    <div
                        className={[
                            'flex items-center gap-2 text-white font-semibold tracking-wide leading-none',
                            titleClassName || '',
                        ].join(' ')}
                        role="heading"
                        aria-level={titleAriaLevel}
                    >
                        {titleIcon || null}
                        {typeof title === 'string' ? <span>{title}</span> : title || null}
                    </div>
                </div>
            ) : null}

            <div className="cp-body">
                {header || null}

                {topRow ? (
                    <div
                        className={[
                            'grid grid-cols-2 place-items-center',
                            'gap-[var(--cp-gap)]',
                            'mt-[var(--cp-space-sm)]',
                        ].join(' ')}
                    >
                        {topRow}
                    </div>
                ) : null}

                {cross ? (
                    <div className="mt-[var(--cp-space-md)] cp-cross-container">
                        {cross}
                    </div>
                ) : null}

                {footer || null}
            </div>
        </div>
    );
};

// PropTypes removed to reduce runtime dependency; component preserves behavior via JS defaults

export default ControlPadLayout;
