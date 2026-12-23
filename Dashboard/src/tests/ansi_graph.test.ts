import { describe, expect, it } from 'vitest';
import { convertAnsiToHtml } from '../utils/ansi';
import { devicesFromGraph } from '../utils/graph';

describe('convertAnsiToHtml', () => {
  it('escapes HTML in log text', () => {
    expect(convertAnsiToHtml('<img src=x onerror=alert(1)> & "q"')).toBe(
      '&lt;img src=x onerror=alert(1)&gt; &amp; &quot;q&quot;'
    );
  });

  it('renders colours and resets', () => {
    expect(convertAnsiToHtml('\x1b[31mred\x1b[0m plain')).toBe('<span style="color:#cc0000">red</span> plain');
  });

  it('leaves unknown escape sequences as text', () => {
    expect(convertAnsiToHtml('\x1b[2Kx')).toContain('x');
  });
});

describe('devicesFromGraph', () => {
  const graph = {
    nodes: [
      { id: 'p1', class: 'C3000SyringePump', connection_mode: 'tcpip', address: '1.2.3.4', port: 5000 },
      { id: 'flask', class: 'ChemputerFlask' },
      { name: 'chiller', class: 'PolarBearPlus', connection_mode: 'modbustcp' },
      { id: 'bme', class: 'BME280Sensor', connection_mode: 'tcpip' },
    ],
  };

  it('keeps hardware nodes of the requested types', () => {
    const devices = devicesFromGraph(graph, ['C3000SyringePump', 'PolarBearPlus']);
    expect(devices.map((d) => d.name)).toEqual(['p1', 'chiller']);
    expect(devices[0].address).toBe('1.2.3.4');
  });

  it('copes with input that is not a graph', () => {
    expect(devicesFromGraph(null, ['X'])).toEqual([]);
    expect(devicesFromGraph({ nodes: 'nope' }, ['X'])).toEqual([]);
  });
});
