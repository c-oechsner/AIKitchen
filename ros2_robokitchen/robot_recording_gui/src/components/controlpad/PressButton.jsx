import { usePressHold } from '../../hooks/usePressHold';
import { ChevronUp, ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react';

const PressButton = ({
    direction,
    label,
    onStart,
    onEnd,
    disabled,
    variant = 'primary',
    size,
    className,
    style,
    labelSide = 'bottom',
    active = false,              
}) => {
    const { pressed, bind } = usePressHold({ onStart, onEnd, disabled });

    const IconFromDirection = {
        up: ChevronUp, down: ChevronDown, left: ChevronLeft, right: ChevronRight,
    }[direction || 'up'];

    const icon = <IconFromDirection size="1.4em" strokeWidth={2.5} />;

    const isH = labelSide === 'left' || labelSide === 'right';
    const dirClass =
        labelSide === 'top' ? 'flex-col-reverse'
            : labelSide === 'bottom' ? 'flex-col'
                : labelSide === 'left' ? 'flex-row-reverse' : 'flex-row';

    const isActive = !!active || !!pressed;      // pointer OR keyboard

    return (
        <div className={['flex flex-nowrap items-center justify-center', dirClass, isH ? 'gap-[10px]' : 'gap-[8px]'].join(' ')}>
            <button
                type="button"
                aria-label={label}
                aria-pressed={isActive}
                data-active={isActive ? 'true' : 'false'}
                disabled={!!disabled}
                {...bind}
                onContextMenu={(e) => e.preventDefault()}
                style={{
                    ...(size ? { '--cp-btn-size': `${size}px` } : null),
                    ...style,
                }}
                className={[
                    'cp-btn',
                    variant === 'primary' ? 'cp-btn--primary' : 'cp-btn--gray',
                    'cp-btn--arrow',
                    'inline-flex items-center justify-center',
                    'focus-visible:ring-2 ring-[color:var(--cp-ring)]',
                    className || '',
                ].join(' ')}
            >
                {icon}
            </button>

            {label && (
                <div
                    className={[
                        'text-[13px] text-gray-800',
                        'inline-flex items-baseline gap-[6px] whitespace-nowrap flex-none',
                        isH ? (labelSide === 'left' ? 'justify-end text-right' : 'justify-start text-left') : 'justify-center text-center',
                    ].join(' ')}
                >
                    <span className="font-bold leading-[1]" style={{ fontSize: 'calc(var(--cp-btn-size) * 0.12)' }}>{label}</span>
                </div>
            )}
        </div>
    );
};

// PropTypes removed to reduce runtime dependency; component preserves behavior via JS defaults

export default PressButton;
