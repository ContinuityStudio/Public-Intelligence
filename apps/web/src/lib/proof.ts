/**
 * How to check one finding. A stored claim and a monthly figure have the same proof on the site, so both
 * are turned into one shape here.
 */
import { t } from '../strings/en';
import type { Cell, ClaimProof, Dates, Epistemic, FigureProof, ProofParts, Source } from './types';

export interface Check extends ProofParts {
  text: string;
  epistemic: Epistemic;
  confidence: 'low' | 'medium' | 'high';
  sources: Source[];
  dates: Dates;
  definitions: string[];
  limitations: string[];
  table: Row[];
  versions: ClaimProof['versions'];
  /** What a report of a mistake is about. */
  about: 'claim' | 'indicator';
  reference: string;
}
type Row = Record<string, string | number | boolean | null>;

/** A hidden or missing figure says so, in the table and in the download. */
const plain = (cell: Cell): number | string => (cell.state === 'shown' ? cell.value : cell.state === 'hidden' ? t.value.hidden : t.value.missing);

/** An expected level is a calculation. More than one decimal would look more exact than it is. */
const rounded = (value: number | null): number | null => (value === null ? null : +value.toFixed(1));

export const claimCheck = (found: ClaimProof): Check => ({
  ...found,
  ...found.claim,
  table: found.rows,
  about: 'claim',
  reference: String(found.claim.claim_id),
});

export const figureCheck = (found: FigureProof): Check => ({
  ...found,
  text: t.proof.figure(found.measure.label, found.place.name),
  table: found.rows.map((r) => ({
    ward: found.place.name,
    kind: found.measure.label,
    month: r.month,
    reports: plain(r.reports),
    provisional: r.reports.state === 'shown' ? r.reports.provisional : null,
    expected: rounded(r.expected),
    range_low: rounded(r.range_low),
    range_high: rounded(r.range_high),
    times_expected: plain(r.ratio),
  })),
  versions: [],
  about: 'indicator',
  reference: `${found.measure.measure_group} ${found.place.place_id}`,
});

const field = (value: Row[string] | undefined): string => {
  const text = String(value ?? '');
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
};

/**
 * The rows as a CSV file. Source, dates and licence are columns, so that they stay with the figures when
 * somebody copies a few rows.
 */
export function csv(check: Check, marker: string | undefined): Response {
  const about: Row = {
    finding: check.text,
    status: t.status[check.epistemic],
    confidence: t.confidence[check.confidence],
    review: t.proof.review[check.review].label,
    period_start: check.dates.start,
    period_end: check.dates.end,
    fetched: check.dates.fetched?.slice(0, 10) ?? '',
    sources: check.sources.map((s) => `${s.title} (${s.publisher}) ${s.url}`).join('; '),
    licences: [...new Set(check.sources.map((s) => `${s.publisher}: ${s.licence}`))].join('; '),
    read_with_care: check.limitations.join(' '),
    ...(marker && { not_released: marker }),
  };
  const rows = check.table.map((row) => ({ ...row, ...about }));
  const names = Object.keys(rows[0] ?? about);
  const lines = [names.join(','), ...rows.map((row: Row) => names.map((name) => field(row[name])).join(','))];
  return new Response(`${lines.join('\r\n')}\r\n`, { headers: { 'content-type': 'text/csv; charset=utf-8' } });
}
