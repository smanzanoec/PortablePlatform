// A reading looks like "temperature: 21.5" or "pressure=1013". The key must
// start with a letter, so timestamps such as "12:30:45" are not mistaken for
// a sensor called "12".
const READING = /([A-Za-z_][A-Za-z0-9_]*)\s*[:=]\s*(-?\d+(?:\.\d+)?)/;

export interface Reading {
  key: string;
  value: number;
}

export const parseReading = (line: string): Reading | null => {
  const m = line.match(READING);
  return m ? { key: m[1], value: parseFloat(m[2]) } : null;
};

/**
 * Splits streamed text into complete lines.
 *
 * Log output arrives in arbitrary chunks, so a line such as "temp: 23.5" may
 * be split across two messages. Partial lines are kept until their newline
 * arrives.
 */
export class LineBuffer {
  private partial = '';

  push(chunk: string): string[] {
    const text = this.partial + chunk;
    const lines = text.split(/\r?\n/);
    this.partial = lines.pop() ?? '';
    return lines;
  }

  reset(): void {
    this.partial = '';
  }
}

/** Average consecutive points into buckets so at most ~maxPoints remain. */
export const decimateEven = (x: number[], y: number[], maxPoints: number) => {
  if (x.length <= maxPoints) return { x, y };
  const bucket = Math.ceil(x.length / maxPoints);
  const dx: number[] = [];
  const dy: number[] = [];
  for (let i = 0; i < x.length; i += bucket) {
    const end = Math.min(i + bucket, x.length);
    let sx = 0;
    let sy = 0;
    for (let j = i; j < end; j++) {
      sx += x[j];
      sy += y[j];
    }
    dx.push(sx / (end - i));
    dy.push(sy / (end - i));
  }
  return { x: dx, y: dy };
};

export const sensorColor = (name: string): string => {
  const n = name.toLowerCase();
  if (n.includes('conductivity')) return '#AEC6CF';
  if (n.includes('thermocouple')) return '#77DD77';
  if (n.includes('bme')) return '#FFB347';
  if (n.includes('chiller')) return '#B39EB5';
  return '#000000';
};

/** Keeps the last `maxPoints` of a growing series without slicing on every push. */
export const appendPoint = (
  series: { x: number[]; y: number[] },
  t: number,
  value: number,
  maxPoints: number
) => {
  series.x.push(t);
  series.y.push(value);
  // Trim in batches (up to 10% overshoot) instead of on every point.
  if (series.x.length > maxPoints * 1.1) {
    const start = series.x.length - maxPoints;
    series.x = series.x.slice(start);
    series.y = series.y.slice(start);
  }
  return series;
};
