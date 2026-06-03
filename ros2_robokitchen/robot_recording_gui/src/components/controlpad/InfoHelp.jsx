import { useEffect, useRef, useState } from 'react';
// PropTypes removed to reduce runtime dependency
import './infoHelp.css';
import { Info } from 'lucide-react';

export const InfoHelp = ({ title = 'Help', items }) => {
    const [open, setOpen] = useState(false);
    const cardRef = useRef(null);

    useEffect(() => {
        if (!open) return;
        cardRef.current?.focus();
        const onKey = (e) => e.key === 'Escape' && setOpen(false);
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, [open]);

    useEffect(() => {
        if (!open) return;
        const onDocClick = (e) => {
            if (!cardRef.current?.contains(e.target)) setOpen(false);
        };
        document.addEventListener('pointerdown', onDocClick);
        return () => document.removeEventListener('pointerdown', onDocClick);
    }, [open]);

    return (
        <div className="info-wrap">
            <button
                className="info-btn hover:bg-white/10 transition-colors"
                type="button"
                aria-label="Show help"
                aria-haspopup="dialog"
                aria-expanded={open ? 'true' : 'false'}
                onClick={() => setOpen((v) => !v)}
                onKeyDown={(e) => e.stopPropagation()}
                onKeyUp={(e) => e.stopPropagation()}
            >
                <Info size={18} strokeWidth={2.2} />
            </button>

            {open && (
                <div
                    ref={cardRef}
                    role="dialog"
                    tabIndex={-1}
                    aria-modal="true"
                    aria-label={`${title} dialog`}
                    className="info-popover"
                    onKeyDown={(e) => e.stopPropagation()}
                    onKeyUp={(e) => e.stopPropagation()}
                >
                    <div className="info-popover-header">{title}</div>
                    <ul className="info-popover-list">
                        {items?.map((node, i) => (
                            <li key={i}>{node}</li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );
};

// PropTypes removed to reduce runtime dependency; component preserves behavior via JS defaults

// Export a styled <kbd> helper for docs/shortcuts
export const Kbd = (props) => <kbd className="info-kbd" {...props} />;

export default InfoHelp;
