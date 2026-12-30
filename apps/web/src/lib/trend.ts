/** The geometry of the trend chart. All positions are per cent of the drawing, so it fits every width. */
import type { MonthPoint } from './types';

export interface Trend {
  points: MonthPoint[];
}
const round = (n: number) => +n.toFixed(2);
const ratio = (p: MonthPoint): number | null => (p.ratio.state === 'shown' ? p.ratio.value : null);
const provisional = (p: MonthPoint) => p.reports.state === 'shown' && p.reports.provisional;
/** The expected range as times expected, on the scale of the lines. */
const range = (p: MonthPoint) =>
  p.range && p.range.expected > 0 ? { low: p.range.low / p.range.expected, high: p.range.high / p.range.expected } : null;

export function plot(lines: MonthPoint[][]) {
  const months = lines[0]!.map((p) => p.month);
  const top = Math.max(2, ...lines.flat().map((p) => ratio(p) ?? 0), ...lines[0]!.map((p) => range(p)?.high ?? 0)) * 1.05;
  const step = Math.ceil(top / 5);
  const x = (i: number) => round((100 * i) / Math.max(1, months.length - 1));
  const y = (v: number) => round(100 - (100 * v) / top);
  const cut = lines[0]!.findLastIndex((p) => !provisional(p));

  /** Joined parts of a line. A month without a figure breaks it, and `h0` keeps a lone month visible. */
  const path = (points: MonthPoint[], from: number, to: number) => {
    let joined = false;
    let d = '';
    for (let i = from; i <= to; i += 1) {
      const value = ratio(points[i]!);
      if (value !== null) d += joined ? `L${x(i)} ${y(value)}` : `M${x(i)} ${y(value)}h0`;
      joined = value !== null;
    }
    return d;
  };
  const band = () => {
    let d = '';
    let run: { i: number; low: number; high: number }[] = [];
    const close = () => {
      if (run.length > 1) {
        const back = run.toReversed().map((r) => `${x(r.i)} ${y(r.low)}`);
        d += `M${[...run.map((r) => `${x(r.i)} ${y(r.high)}`), ...back].join('L')}Z`;
      }
      run = [];
    };
    lines[0]!.forEach((p, i) => {
      const r = range(p);
      if (r) run.push({ i, ...r });
      else close();
    });
    close();
    return d;
  };
  /** The area between the leading line and the top of its expected range, in settled months. */
  const above = () => {
    const at = lines[0]!.map((p) => ({ value: ratio(p), high: range(p)?.high ?? null }));
    let d = '';
    for (let i = 1; i <= cut; i += 1) {
      const [a, b] = [at[i - 1]!, at[i]!];
      if (a.value === null || b.value === null || a.high === null || b.high === null) continue;
      const [da, db] = [a.value - a.high, b.value - b.high];
      if (da <= 0 && db <= 0) continue;
      const t = da * db < 0 ? da / (da - db) : null;
      const cross = t === null ? '' : `L${round(x(i - 1) + t * (x(i) - x(i - 1)))} ${y(a.high + t * (b.high - a.high))}`;
      d +=
        t === null
          ? `M${x(i - 1)} ${y(a.high)}L${x(i - 1)} ${y(a.value)}L${x(i)} ${y(b.value)}L${x(i)} ${y(b.high)}Z`
          : da > 0
            ? `M${x(i - 1)} ${y(a.high)}L${x(i - 1)} ${y(a.value)}${cross}Z`
            : `M${x(i)} ${y(b.high)}L${x(i)} ${y(b.value)}${cross}Z`;
    }
    return d;
  };

  /** Where each name goes: beside the end of its line, but never on top of another name. */
  const ends = lines.map((points) => {
    const i = points.findLastIndex((p) => ratio(p) !== null);
    return i < 0 ? 50 : y(ratio(points[i]!)!);
  });
  const GAP = 14;
  const order = ends.map((_, i) => i).toSorted((a, b) => ends[a]! - ends[b]!);
  order.forEach((k, n) => {
    if (n) ends[k] = Math.max(ends[k]!, ends[order[n - 1]!]! + GAP);
  });
  const over = Math.max(0, ends[order.at(-1)!]! - 94);

  const last = months.length - 1;
  return {
    band: band(),
    above: above(),
    lines: lines.map((points) => ({ settled: path(points, 0, cut), provisional: path(points, Math.max(0, cut), last) })),
    ends: ends.map((e) => round(e - over)),
    cut: cut >= 0 && cut < last ? x(cut) : null,
    gaps: lines.flat().some((p) => ratio(p) === null),
    rows: Array.from({ length: Math.floor(top / step) + 1 }, (_, i) => ({ value: i * step, at: y(i * step) })),
    ticks: months.flatMap((month, i) => ((i % 6 === 0 && last - i > 2) || i === last ? [{ month, at: x(i), edge: i === 0 || i === last }] : [])),
  };
}
