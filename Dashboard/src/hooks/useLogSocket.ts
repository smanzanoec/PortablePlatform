import { useCallback, useEffect, useRef, useState } from 'react';
import { wsUrl } from '../api/client';

interface Options {
  /** Called for every message, e.g. to parse sensor readings. */
  onMessage?: (chunk: string) => void;
  /** Reconnect after the socket closes. Read on every close, so it can change. */
  shouldReconnect?: () => boolean;
  reconnectDelayMs?: number;
  /** Keep at most this many characters of log text in state. */
  maxChars?: number;
}

const DEFAULT_MAX_CHARS = 500_000;

/**
 * Follows a backend log WebSocket and accumulates its text.
 *
 * Callbacks are kept in refs, so the socket always sees their latest
 * versions (the old pages captured stale state in the close handler and
 * never reconnected).
 */
export function useLogSocket(path: string, options: Options = {}) {
  const [logs, setLogs] = useState('');
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const unmountedRef = useRef(false);
  const optionsRef = useRef(options);
  optionsRef.current = options;

  const append = useCallback((text: string) => {
    const max = optionsRef.current.maxChars ?? DEFAULT_MAX_CHARS;
    setLogs((prev) => {
      const next = prev + text;
      return next.length > max ? next.slice(next.length - max) : next;
    });
  }, []);

  const connect = useCallback(() => {
    if (timerRef.current) clearTimeout(timerRef.current);
    const old = wsRef.current;
    if (old && (old.readyState === WebSocket.OPEN || old.readyState === WebSocket.CONNECTING)) {
      old.onclose = null;
      old.close();
    }

    const ws = new WebSocket(wsUrl(path));
    ws.onopen = () => setConnected(true);
    ws.onmessage = (event) => {
      const text = String(event.data);
      append(text);
      optionsRef.current.onMessage?.(text);
    };
    ws.onclose = () => {
      setConnected(false);
      if (unmountedRef.current) return;
      if (optionsRef.current.shouldReconnect?.() ?? true) {
        timerRef.current = setTimeout(() => {
          if (!unmountedRef.current && wsRef.current === ws) connect();
        }, optionsRef.current.reconnectDelayMs ?? 1000);
      }
    };
    wsRef.current = ws;
  }, [path, append]);

  useEffect(() => {
    unmountedRef.current = false;
    connect();
    return () => {
      unmountedRef.current = true;
      if (timerRef.current) clearTimeout(timerRef.current);
      const ws = wsRef.current;
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
    };
  }, [connect]);

  const clear = useCallback(() => setLogs(''), []);

  return { logs, connected, append, clear, reconnect: connect };
}
