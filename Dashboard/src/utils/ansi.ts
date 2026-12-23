type Style = { color?: string; background?: string; bold?: boolean; underline?: boolean };

const COLORS: Record<number, string> = {
  30: '#000000', 31: '#cc0000', 32: '#4e9a06', 33: '#c4a000', 34: '#3465a4', 35: '#75507b', 36: '#06989a', 37: '#d3d7cf',
  90: '#555753', 91: '#ef2929', 92: '#8ae234', 93: '#fce94f', 94: '#729fcf', 95: '#ad7fa8', 96: '#34e2e2', 97: '#eeeeec',
};
const BACKGROUNDS: Record<number, string> = {
  40: '#000000', 41: '#cc0000', 42: '#4e9a06', 43: '#c4a000', 44: '#3465a4', 45: '#75507b', 46: '#06989a', 47: '#d3d7cf',
  100: '#555753', 101: '#ef2929', 102: '#8ae234', 103: '#fce94f', 104: '#729fcf', 105: '#ad7fa8', 106: '#34e2e2', 107: '#eeeeec',
};

const escapeHtml = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const openSpan = (style: Style) => {
  const css: string[] = [];
  if (style.color) css.push(`color:${style.color}`);
  if (style.background) css.push(`background-color:${style.background}`);
  if (style.bold) css.push('font-weight:bold');
  if (style.underline) css.push('text-decoration:underline');
  return css.length ? `<span style="${css.join(';')}">` : '';
};

const hasStyle = (s: Style) => !!(s.color || s.background || s.bold || s.underline);

/** Render terminal output with ANSI SGR colour codes as safe HTML. */
export function convertAnsiToHtml(text: string): string {
  let html = '';
  let style: Style = {};
  let i = 0;
  while (i < text.length) {
    if (text[i] === '\x1b' && text[i + 1] === '[') {
      const end = text.indexOf('m', i + 2);
      if (end !== -1 && /^[\d;]*$/.test(text.slice(i + 2, end))) {
        const codes = text
          .slice(i + 2, end)
          .split(';')
          .map((c) => parseInt(c, 10))
          .filter((n) => !isNaN(n));
        if (hasStyle(style)) html += '</span>';
        if (codes.length === 0 || codes.includes(0)) {
          style = {};
        } else {
          for (const code of codes) {
            if (code === 1) style.bold = true;
            else if (code === 4) style.underline = true;
            else if (COLORS[code]) style.color = COLORS[code];
            else if (BACKGROUNDS[code]) style.background = BACKGROUNDS[code];
            else if (code === 22) style.bold = false;
            else if (code === 24) style.underline = false;
            else if (code === 39) delete style.color;
            else if (code === 49) delete style.background;
          }
        }
        html += openSpan(style);
        i = end + 1;
        continue;
      }
    }
    // Copy plain text up to the next escape in one go.
    const next = text.indexOf('\x1b', i + 1);
    const chunk = next === -1 ? text.slice(i) : text.slice(i, next);
    html += escapeHtml(chunk);
    i += chunk.length;
  }
  if (hasStyle(style)) html += '</span>';
  return html;
}
