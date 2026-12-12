import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, X } from 'lucide-react';
import { imageFallback } from '../data/categories';
import { cx } from '../lib/format';

/**
 * Magnetic Carousel (ported from the Originkit/Framer component to plain
 * React/JSX and adapted for this app):
 *
 * A row of image bars that magnify as the cursor nears — macOS-dock style,
 * the bar under the cursor grows most and neighbours taper by distance.
 * Clicking a bar expands it and blurs the rest; click again, the backdrop,
 * or Escape to collapse. Hover motion runs through a rAF easing loop so it
 * tracks the cursor smoothly; open/close uses a CSS transition.
 *
 * Adaptations vs. the original snippet:
 * - Responsive bar sizes (viewport-aware) instead of fixed pixels.
 * - Real <button> bars: keyboard operable, aria-expanded, Esc to close.
 * - prefers-reduced-motion disables the hover magnify.
 * - Bars carry a label + link CTA when expanded (items[].href).
 * - On small screens, non-open bars collapse away instead of overflowing.
 */
export default function MagneticCarousel({ items, ariaLabel = 'Featured event categories' }) {
  const containerRef = useRef(null);
  const targetRef = useRef(items.map(() => 0));
  const curRef = useRef(items.map(() => 0));
  const loopRef = useRef(0);
  const closeTimer = useRef(0);
  const [factors, setFactors] = useState(() => items.map(() => 0));
  const [open, setOpen] = useState(null);
  const [closing, setClosing] = useState(false);
  const [viewportW, setViewportW] = useState(() =>
    typeof window !== 'undefined' ? window.innerWidth : 1200,
  );
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    const onResize = () => setViewportW(window.innerWidth);
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    const onMq = () => setReducedMotion(mq.matches);
    onMq();
    window.addEventListener('resize', onResize);
    mq.addEventListener?.('change', onMq);
    return () => {
      window.removeEventListener('resize', onResize);
      mq.removeEventListener?.('change', onMq);
    };
  }, []);

  useEffect(() => {
    targetRef.current = items.map(() => 0);
    curRef.current = items.map(() => 0);
    setFactors(items.map(() => 0));
    setOpen(null);
  }, [items]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') close();
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      cancelAnimationFrame(loopRef.current);
      window.clearTimeout(closeTimer.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const startLoop = useCallback(() => {
    if (loopRef.current) return;
    const step = () => {
      const tgt = targetRef.current;
      const cur = curRef.current;
      let moving = false;
      for (let i = 0; i < cur.length; i++) {
        const d = (tgt[i] ?? 0) - cur[i];
        if (Math.abs(d) > 0.001) {
          cur[i] += d * 0.2;
          moving = true;
        } else {
          cur[i] = tgt[i] ?? 0;
        }
      }
      setFactors([...cur]);
      loopRef.current = moving ? requestAnimationFrame(step) : 0;
    };
    loopRef.current = requestAnimationFrame(step);
  }, []);

  const close = useCallback(() => {
    targetRef.current = items.map(() => 0);
    curRef.current = items.map(() => 0);
    setFactors(items.map(() => 0));
    setClosing(true);
    window.clearTimeout(closeTimer.current);
    closeTimer.current = window.setTimeout(() => setClosing(false), 380);
    setOpen(null);
  }, [items]);

  // Responsive geometry
  const isMobile = viewportW < 640;
  const gap = isMobile ? 8 : 14;
  const collapsedWidth = viewportW < 640 ? 54 : viewportW < 1024 ? 76 : 104;
  const hoverWidth = Math.round(collapsedWidth * 1.9);
  const collapsedHeight = viewportW < 640 ? 280 : 340;
  const hoverHeight = collapsedHeight + 56;
  const openWidth = Math.min(520, Math.round(viewportW * (isMobile ? 0.84 : 0.42)));
  const openHeight = Math.round(openWidth * 0.92);
  const influence = 220;

  const setTargetFromCursor = (clientX) => {
    const el = containerRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const cx = clientX - rect.left;
    const n = items.length;
    const totalBase = n * collapsedWidth + (n - 1) * gap;
    const startX = (rect.width - totalBase) / 2;
    targetRef.current = items.map((_, i) => {
      const center = startX + i * (collapsedWidth + gap) + collapsedWidth / 2;
      const dist = Math.abs(cx - center);
      const f = Math.max(0, 1 - dist / influence);
      return f * f * (3 - 2 * f); // smoothstep falloff
    });
    startLoop();
  };

  const onMove = (e) => {
    if (open !== null || reducedMotion) return;
    setTargetFromCursor(e.clientX);
  };

  const onLeave = () => {
    if (open !== null) return;
    targetRef.current = items.map(() => 0);
    startLoop();
  };

  const sizeFor = (i) => {
    if (open !== null) {
      if (i === open) return { width: openWidth, height: openHeight };
      return isMobile
        ? { width: 0, height: collapsedHeight, hidden: true }
        : { width: collapsedWidth, height: collapsedHeight };
    }
    const f = factors[i] ?? 0;
    return {
      width: collapsedWidth + (hoverWidth - collapsedWidth) * f,
      height: collapsedHeight + (hoverHeight - collapsedHeight) * f,
    };
  };

  const barTransition =
    open !== null || closing
      ? 'width 0.38s cubic-bezier(0.44,0,0.56,1), height 0.38s cubic-bezier(0.44,0,0.56,1), filter 0.38s cubic-bezier(0.44,0,0.56,1), opacity 0.38s cubic-bezier(0.44,0,0.56,1)'
      : 'none';

  return (
    <div className="relative" role="group" aria-label={ariaLabel}>
      {/* Backdrop — click to close when a bar is open */}
      <div
        aria-hidden
        onClick={close}
        className="absolute inset-0 z-[1]"
        style={{ pointerEvents: open !== null ? 'auto' : 'none' }}
      />
      <div
        ref={containerRef}
        onMouseMove={onMove}
        onMouseLeave={onLeave}
        className="relative flex items-center justify-center overflow-visible max-lg:overflow-x-clip"
        style={{ gap, minHeight: Math.max(hoverHeight, openHeight) + 8 }}
      >
        {items.map((item, i) => {
          const { width, height, hidden } = sizeFor(i);
          const isOpen = open === i;
          const blurred = open !== null && !isOpen;
          const f = factors[i] ?? 0;
          const showLabel = isOpen || f > 0.45;
          return (
            <div
              key={item.label}
              role="button"
              tabIndex={hidden ? -1 : 0}
              aria-expanded={isOpen}
              aria-label={
                isOpen
                  ? `${item.label} — expanded. Activate to collapse.`
                  : `${item.label} — activate to expand`
              }
              onClick={(e) => {
                e.stopPropagation();
                if (isOpen) close();
                else {
                  window.clearTimeout(closeTimer.current);
                  setClosing(false);
                  setOpen(i);
                }
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  if (isOpen) close();
                  else {
                    window.clearTimeout(closeTimer.current);
                    setClosing(false);
                    setOpen(i);
                  }
                }
              }}
              className={cx(
                'relative shrink-0 cursor-pointer overflow-hidden rounded-2xl text-left shadow-card focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500',
                hidden && 'pointer-events-none',
              )}
              style={{
                width,
                height,
                transition: barTransition,
                willChange: 'width, height',
                zIndex: isOpen ? 3 : 2,
                filter: blurred ? 'blur(2px)' : 'none',
                opacity: hidden ? 0 : blurred ? 0.55 : 1,
                visibility: hidden ? 'hidden' : 'visible',
              }}
            >
              <img
                src={item.src}
                alt=""
                loading="lazy"
                draggable={false}
                onError={(e) => {
                  e.currentTarget.src = imageFallback(item.label);
                }}
                className="absolute inset-0 h-full w-full select-none object-cover"
              />
              <span
                className="absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-ink-950/70 via-ink-950/25 to-transparent"
                aria-hidden
              />
              <span
                className={cx(
                  'absolute inset-x-0 bottom-0 p-4 text-white transition-opacity duration-200',
                  showLabel ? 'opacity-100' : 'opacity-0',
                )}
              >
                <span className="block text-base font-extrabold leading-tight sm:text-lg">
                  {item.label}
                </span>
                {item.sublabel && (
                  <span className="mt-0.5 block text-[13px] leading-snug text-white/85">
                    {item.sublabel}
                  </span>
                )}
                {isOpen && item.href && (
                  <Link
                    to={item.href}
                    onClick={(e) => e.stopPropagation()}
                    className="mt-3 inline-flex h-9 items-center gap-1.5 rounded-lg bg-white px-3.5 text-sm font-bold text-ink-900 transition hover:bg-brand-50"
                  >
                    Explore <ArrowRight className="h-4 w-4" aria-hidden />
                  </Link>
                )}
              </span>
              {isOpen && (
                <span className="absolute right-3 top-3 flex h-8 w-8 items-center justify-center rounded-full bg-ink-950/60 text-white backdrop-blur-sm" aria-hidden>
                  <X className="h-4 w-4" />
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
