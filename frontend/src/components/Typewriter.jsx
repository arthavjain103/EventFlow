import { useEffect, useMemo, useState } from 'react';
import { cx } from '../lib/format';

/**
 * Typewriter (ported from the Originkit/Framer snippet to plain React):
 * types a list of strings one character at a time, holds, deletes, then
 * moves to the next — looping when there is more than one string. An
 * optional static `prefix` renders before the typed segment.
 *
 * Timing props (ms): typeSpeed per character, deleteSpeed per character,
 * holdMs pause on a fully-typed word before deleting.
 *
 * Adaptations vs. the snippet: no framer-motion (cursor blink is CSS),
 * prefers-reduced-motion renders the first string statically, and the
 * animated text is aria-hidden with a screen-reader-only static list.
 */
export default function Typewriter({
  texts = [],
  prefix = '',
  typeSpeed = 70,
  deleteSpeed = 100,
  holdMs = 1500,
  showCursor = true,
  hideCursorOnType = false,
  cursorChar = '_',
  className,
  prefixClassName,
  typedClassName,
  cursorClassName,
}) {
  const list = useMemo(
    () => (Array.isArray(texts) ? texts.filter((t) => typeof t === 'string' && t.length > 0) : []),
    [texts],
  );
  const listKey = list.join('\n');

  const [reducedMotion] = useState(
    () =>
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
  );
  const [displayText, setDisplayText] = useState('');
  const [isDeleting, setIsDeleting] = useState(false);
  const [textIndex, setTextIndex] = useState(0);

  // Reset the state machine when the phrase list changes.
  useEffect(() => {
    setDisplayText('');
    setIsDeleting(false);
    setTextIndex(0);
  }, [listKey]);

  useEffect(() => {
    if (reducedMotion || list.length === 0) return;
    const current = list[textIndex % list.length] ?? '';
    let delay;
    let advance;

    if (!isDeleting) {
      if (displayText.length < current.length) {
        delay = typeSpeed;
        advance = () => setDisplayText((prev) => prev + current[prev.length]);
      } else if (list.length > 1) {
        delay = holdMs;
        advance = () => setIsDeleting(true);
      } else {
        return; // single phrase stays fully typed
      }
    } else if (displayText.length > 0) {
      delay = deleteSpeed;
      advance = () => setDisplayText((prev) => prev.slice(0, -1));
    } else {
      delay = Math.min(holdMs, 400); // brief pause before the next phrase
      advance = () => {
        setIsDeleting(false);
        setTextIndex((prev) => (prev + 1) % list.length);
      };
    }

    const timer = window.setTimeout(advance, delay);
    return () => window.clearTimeout(timer);
  }, [displayText, isDeleting, textIndex, list, typeSpeed, deleteSpeed, holdMs, reducedMotion]);

  const current = list[textIndex % list.length] ?? '';
  const renderedText = reducedMotion ? list[0] ?? '' : displayText;
  const activelyTyping =
    !reducedMotion &&
    list.length > 0 &&
    (isDeleting || (displayText.length > 0 && displayText.length < current.length));
  const cursorHidden = hideCursorOnType && activelyTyping;

  return (
    <span className={className}>
      <span aria-hidden="true">
        {prefix ? <span className={prefixClassName}>{prefix}</span> : null}
        <span className={typedClassName}>{renderedText}</span>
        {showCursor && (
          <span
            className={cx('typewriter-cursor ml-1', cursorHidden ? 'invisible' : '', cursorClassName)}
          >
            {cursorChar}
          </span>
        )}
      </span>
      {list.length > 0 && <span className="sr-only">{list.join('. ')}</span>}
    </span>
  );
}
