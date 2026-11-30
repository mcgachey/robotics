import { useCallback, useEffect, useRef, useState } from 'react';
import { errorMessage, get, put } from './api';

export interface Note {
  text: string;
  version: string;
}

export const NOTES_POLL_MS = 5000;

/**
 * The server's copy of one note, re-fetched every few seconds while `active` and the browser tab is visible.
 * `url` is the note's API path. `note` is null until the first fetch of that url succeeds.
 */
export function useLessonNotes(url: string, active: boolean) {
  const [loaded, setLoaded] = useState<{ url: string; note: Note | null; error: string }>({ url, note: null, error: '' });
  const generation = useRef(0); // bumped by a save, so that a fetch started before it is ignored
  const refreshRef = useRef<() => void>(() => {});

  useEffect(() => {
    if (!active) return;
    let stopped = false;
    let busy = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const poll = async () => {
      clearTimeout(timer);
      if (stopped || busy || document.hidden) return; // becoming visible again restarts it
      busy = true;
      const started = generation.current;
      try {
        const note = await get<Note>(url);
        if (!stopped && started === generation.current) setLoaded({ url, note, error: '' });
      } catch (e) {
        // Keep showing what we had.
        if (!stopped) setLoaded((l) => ({ url, note: l.url === url ? l.note : null, error: errorMessage(e) }));
      }
      busy = false;
      if (!stopped) timer = setTimeout(poll, NOTES_POLL_MS);
    };
    refreshRef.current = () => void poll();
    document.addEventListener('visibilitychange', poll);
    void poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
      document.removeEventListener('visibilitychange', poll);
      refreshRef.current = () => {};
    };
  }, [url, active]);

  const save = useCallback(
    async (text: string, baseVersion: string) => {
      try {
        const note = await put<Note>(url, { text, baseVersion });
        generation.current += 1;
        setLoaded({ url, note, error: '' });
        return note;
      } catch (e) {
        refreshRef.current(); // after a conflict, fetch the other version now
        throw e;
      }
    },
    [url],
  );

  const current = loaded.url === url; // never show another lesson's notes
  return { note: current ? loaded.note : null, error: current ? loaded.error : '', save };
}
