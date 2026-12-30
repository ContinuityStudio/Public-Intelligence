/** The main finding of a ward, in one sentence. It is made from figures only, and never states a cause. */
import { t } from '../strings/en';
import type { Epistemic, MonthPoint, Period, Series, Signals } from './types';
import { month, times, whole } from './words';

export interface Headline {
  text: string;
  status: Epistemic;
  note: string;
  /** The kind of report that the page leads with. */
  group: string;
  /** The months that the sentence and the note are about. */
  period: Period;
}

const settled = (points: MonthPoint[]): MonthPoint[] =>
  points.filter((p) => !(p.reports.state === 'shown' && p.reports.provisional));

/** The reports of the last 12 settled months. A hidden or missing month makes the total a lower limit. */
function total(points: MonthPoint[]): string {
  const cells = settled(points).slice(-12).map((p) => p.reports);
  const shown = cells.flatMap((c) => (c.state === 'shown' ? [c.value] : []));
  return t.result.total(whole(shown.reduce((a, b) => a + b, 0)), cells.length, shown.length < cells.length);
}

const year = (points: MonthPoint[]): Period => {
  const months = settled(points).slice(-12);
  return { start: months[0]?.month ?? points[0]!.month, end: (months.at(-1) ?? points.at(-1)!).month };
};

/**
 * A ward has a main finding only when the platform's own rule says that a kind of report stands out.
 * If two kinds do, the one furthest from its expected level leads.
 */
export function headline(found: Series, signals: Signals | null): Headline | null {
  if (!signals) return null;
  const name = found.place.name;
  const [main] = signals.signals
    .filter((s) => s.place.place_id === found.place.place_id)
    .flatMap((signal) => {
      const line = found.series.find((s) => s.measure.measure_group === signal.measure.measure_group);
      const last = line && settled(line.months).at(-1);
      return line && last ? [{ signal, line, last, far: last.ratio.state === 'shown' ? Math.abs(Math.log(last.ratio.value)) : 0 }] : [];
    })
    .toSorted((a, b) => b.far - a.far);
  if (!main) return { text: t.result.quiet(name), status: 'reported', note: t.result.quietNote, group: found.series[0]!.measure.measure_group, period: year(found.series[0]!.months) };
  const { signal, line, last } = main;
  const what = t.result.reports(signal.measure.measure_group, signal.measure.label);
  return {
    text:
      last.ratio.state === 'shown'
        ? t.result.finding(what, name, times(last.ratio.value), month(last.month))
        : t.result.findingInWords(what, name, signal.in_words),
    status: signal.epistemic,
    note: total(line.months),
    group: signal.measure.measure_group,
    period: { start: last.month, end: last.month },
  };
}
