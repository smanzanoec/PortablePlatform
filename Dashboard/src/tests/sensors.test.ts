import { describe, expect, it } from 'vitest';
import { appendPoint, decimateEven, LineBuffer, parseReading } from '../utils/sensors';

describe('LineBuffer', () => {
  it('joins a reading split across two chunks', () => {
    const buf = new LineBuffer();
    expect(buf.push('temp: 2')).toEqual([]);
    expect(buf.push('3.5\npressure: 1')).toEqual(['temp: 23.5']);
    expect(buf.push('013\n')).toEqual(['pressure: 1013']);
  });

  it('handles CRLF and several lines per chunk', () => {
    expect(new LineBuffer().push('a: 1\r\nb: 2\r\nc')).toEqual(['a: 1', 'b: 2']);
  });
});

describe('parseReading', () => {
  it('reads key/value pairs', () => {
    expect(parseReading('INFO - thermocouple: -12.5 C')).toEqual({ key: 'thermocouple', value: -12.5 });
    expect(parseReading('pressure=1013')).toEqual({ key: 'pressure', value: 1013 });
  });

  it('does not treat a timestamp as a sensor', () => {
    expect(parseReading('2026-01-01 12:30:45,123 - INFO - started')).toBeNull();
    expect(parseReading('2026-01-01 12:30:45 - bme: 3.2')).toEqual({ key: 'bme', value: 3.2 });
  });
});

describe('decimateEven', () => {
  it('returns small series unchanged', () => {
    expect(decimateEven([1, 2], [3, 4], 10)).toEqual({ x: [1, 2], y: [3, 4] });
  });

  it('averages buckets down to the target size', () => {
    const x = Array.from({ length: 100 }, (_, i) => i);
    const d = decimateEven(x, x, 10);
    expect(d.x).toHaveLength(10);
    expect(d.y[0]).toBe(4.5);
  });
});

describe('appendPoint', () => {
  it('keeps the series bounded', () => {
    let s = { x: [] as number[], y: [] as number[] };
    for (let i = 0; i < 1000; i++) s = appendPoint(s, i, i, 100);
    expect(s.x.length).toBeLessThanOrEqual(110);
    expect(s.x[s.x.length - 1]).toBe(999);
  });
});
