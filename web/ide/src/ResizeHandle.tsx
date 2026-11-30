import { useRef, useState } from 'react';

const KEY_STEP = 20;

interface Props {
  /** Current height of the panel below the handle. */
  height: number;
  /** How much taller that panel may get right now (space the panel above can give up). */
  spare: () => number;
  min: number;
  onResize: (height: number) => void;
}

/** Horizontal divider: drag it, or focus it and use the up/down arrows, to resize the panel below. */
export function ResizeHandle({ height, spare, min, onResize }: Props) {
  const drag = useRef<{ y: number; height: number; max: number } | null>(null);
  const [active, setActive] = useState(false);
  const clamp = (h: number, max: number) => Math.round(Math.max(min, Math.min(h, max)));
  const end = () => {
    drag.current = null;
    setActive(false);
  };

  return (
    <div
      role="separator"
      aria-orientation="horizontal"
      aria-label="Resize code and output panels"
      aria-valuenow={height}
      aria-valuemin={min}
      tabIndex={0}
      data-testid="resize-handle"
      onPointerDown={(e) => {
        if (e.button !== 0) return;
        e.preventDefault(); // no text selection while dragging
        e.currentTarget.setPointerCapture(e.pointerId); // keep receiving moves over the editor
        drag.current = { y: e.clientY, height, max: height + spare() };
        setActive(true);
      }}
      onPointerMove={(e) => {
        const d = drag.current;
        if (d) onResize(clamp(d.height + d.y - e.clientY, d.max));
      }}
      onLostPointerCapture={end}
      onKeyDown={(e) => {
        if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
        e.preventDefault();
        onResize(clamp(height + (e.key === 'ArrowUp' ? KEY_STEP : -KEY_STEP), height + spare()));
      }}
      style={{
        height: 8,
        flexShrink: 0,
        cursor: 'row-resize',
        touchAction: 'none',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        borderTop: '1px solid var(--mantine-color-default-border)',
      }}
    >
      <div
        style={{
          width: 40,
          height: 4,
          borderRadius: 2,
          background: active ? 'var(--mantine-primary-color-filled)' : 'var(--mantine-color-default-border)',
        }}
      />
    </div>
  );
}
