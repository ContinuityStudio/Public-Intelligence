import { t } from '../strings/en';
import type { Band, Candidate, Cell } from './types';

const MONTH = new Intl.DateTimeFormat('en-ZA', { month: 'long', year: 'numeric', timeZone: 'UTC' });
const SHORT = new Intl.DateTimeFormat('en-ZA', { month: 'short', year: 'numeric', timeZone: 'UTC' });
const DAY = new Intl.DateTimeFormat('en-ZA', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

/** "2026-06-01" to "June 2026". */
export const month = (iso: string): string => MONTH.format(new Date(iso));
export const shortMonth = (iso: string): string => SHORT.format(new Date(iso));
export const day = (iso: string): string => DAY.format(new Date(iso));

export const whole = (n: number): string => Math.round(n).toLocaleString('en-ZA');
/** One decimal is as exact as these figures are. */
export const times = (n: number): string => n.toFixed(1);

/** A count for a table. A hidden or missing one says so, and is never an empty cell or a zero. */
export const count = (cell: Cell): string =>
  cell.state === 'shown' ? whole(cell.value) : cell.state === 'hidden' ? t.value.hidden : t.value.missing;
export const ratio = (cell: Cell): string => (cell.state === 'shown' ? times(cell.value) : count(cell));

/** The name of a source that nobody has checked. */
export const candidateName = (c: Candidate): string => c.title || c.publisher || new URL(c.url).hostname;

/** What a figure means, in words. */
export function reading(cell: Cell, band: Band | null): string {
  if (cell.state !== 'shown') return cell.reason;
  return cell.provisional ? t.value.provisional : band ? t.value[band] : '';
}
