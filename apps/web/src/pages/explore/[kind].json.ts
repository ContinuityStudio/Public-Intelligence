/** The figures behind the map on /explore/, one small file for each kind of report. Loaded when it is chosen. */
import type { APIRoute } from 'astro';
import * as data from '../../lib/data';
import { wardCode } from '../../lib/site';

export const getStaticPaths = () =>
  data.groups().flatMap(([kind]) => (data.wardMonths(kind) ? [{ params: { kind } }] : []));

export interface ExploreFile {
  marker?: string;
  months: string[];
  provisional: boolean[];
  /** By ward code: the first letters of the marks, the reports, and the ratios. */
  wards: Record<string, [string, (number | null)[], (number | null)[]]>;
}

export const GET: APIRoute = ({ params }) => {
  const found = data.wardMonths(params.kind!)!;
  const file: ExploreFile = {
    marker: data.MARKER,
    months: found.months,
    provisional: found.provisional,
    wards: Object.fromEntries(
      found.wards.map((w) => [wardCode(w.place.place_id), [w.marks.map((m) => m[0]).join(''), w.reports, w.ratios]]),
    ),
  };
  return new Response(JSON.stringify(file), { headers: { 'content-type': 'application/json' } });
};
