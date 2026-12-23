import { useCallback, useEffect, useRef, useState } from 'react';
import { appendPoint, decimateEven, LineBuffer, parseReading, sensorColor } from '../utils/sensors';

const MAX_POINTS = 100_000;
const TARGET_POINTS = 5_000;
const REFRESH_MS = 500;

export type PlotTrace = Record<string, unknown>;

/**
 * Turns streamed log text into live sensor series.
 *
 * Feed it raw chunks with `ingest`; it buffers partial lines so readings
 * split across WebSocket messages are not lost or mangled.
 */
export function useSensorSeries() {
  const [latest, setLatest] = useState<Record<string, number>>({});
  const [selected, setSelected] = useState<string[]>([]);
  const [liveUpdate, setLiveUpdate] = useState(true);
  const [plotData, setPlotData] = useState<PlotTrace[]>([]);
  const lineBuffer = useRef(new LineBuffer());
  const baseTime = useRef<number | null>(null);
  const series = useRef<Record<string, { x: number[]; y: number[] }>>({});

  const ingest = useCallback((chunk: string) => {
    const updates: Record<string, number> = {};
    for (const line of lineBuffer.current.push(chunk)) {
      const reading = parseReading(line);
      if (!reading) continue;
      if (baseTime.current === null) baseTime.current = Date.now();
      const t = (Date.now() - baseTime.current) / 1000;
      series.current[reading.key] = appendPoint(
        series.current[reading.key] ?? { x: [], y: [] },
        t,
        reading.value,
        MAX_POINTS
      );
      updates[reading.key] = reading.value;
    }
    if (Object.keys(updates).length > 0) setLatest((prev) => ({ ...prev, ...updates }));
  }, []);

  const reset = useCallback(() => {
    lineBuffer.current.reset();
    baseTime.current = null;
    series.current = {};
    setLatest({});
    setSelected([]);
    setPlotData([]);
  }, []);

  useEffect(() => {
    const tick = () => {
      if (!liveUpdate) return;
      const traces: PlotTrace[] = [];
      for (const key of selected) {
        const s = series.current[key];
        if (!s || s.x.length === 0) continue;
        const d = decimateEven(s.x, s.y, TARGET_POINTS);
        traces.push({ x: d.x, y: d.y, type: 'scatter', mode: 'lines', name: key, line: { color: sensorColor(key) } });
      }
      setPlotData(traces);
    };
    const id = setInterval(tick, REFRESH_MS);
    return () => clearInterval(id);
  }, [liveUpdate, selected]);

  return { latest, selected, setSelected, liveUpdate, setLiveUpdate, plotData, ingest, reset };
}

export type SensorSeries = ReturnType<typeof useSensorSeries>;
