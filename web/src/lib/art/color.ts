/**
 * Team colours arrive as one "#RRGGBB" per team, but a single colour rarely
 * works on both themes: Mercedes cyan vanishes on Sand, Williams navy on
 * Grape. These helpers derive what each use needs from the one stored colour.
 */

const INK = '#150724';
const SAND = '#F3EEE2';
/** Card surfaces the art sits on (Sand 50 / Grape 800). */
const SURFACE = { light: '#FBF7EF', dark: '#1F0D35' } as const;
/** Neutral for teams with no known colour (Sand 600). */
export const NEUTRAL = '#5F5443';

type Rgb = [number, number, number];

function parse(hex: string): Rgb {
  const h = hex.replace('#', '');
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)) as Rgb;
}

function toHex([r, g, b]: Rgb): string {
  return '#' + [r, g, b].map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
}

/** WCAG relative luminance. */
function luminance(rgb: Rgb): number {
  const [r, g, b] = rgb.map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(parse(a)), luminance(parse(b))].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

function mix(a: string, b: string, t: number): string {
  const [x, y] = [parse(a), parse(b)];
  return toHex(x.map((v, i) => v + (y[i] - v) * t) as Rgb);
}

/**
 * The team colour nudged until it reads against the card of the given theme:
 * darkened toward ink on light, lifted toward sand on dark. 3:1 is the bar for
 * large type and graphics, which is all this is used for.
 */
export function readableOn(color: string, theme: 'light' | 'dark', min = 3): string {
  const surface = SURFACE[theme];
  const toward = theme === 'light' ? INK : SAND;
  let out = color;
  for (let step = 0; step < 10 && contrast(out, surface) < min; step++) out = mix(color, toward, (step + 1) / 10);
  return out;
}

/** Ink or sand, whichever reads better as text on a fill of this colour. */
export function inkOn(color: string): string {
  return contrast(color, INK) >= contrast(color, SAND) ? INK : SAND;
}

/** A deeper tone of the colour for trims and the unhighlighted record bars. */
export function trimOf(color: string): string {
  return mix(color, INK, 0.32);
}
