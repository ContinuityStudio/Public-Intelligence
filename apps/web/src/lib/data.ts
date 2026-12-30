/**
 * The answers of the read-only API, saved by `pi web-data` before the build.
 *
 * `null` means that the API has no such answer, for example because nothing is published yet. A page must
 * say so. It must never show a zero or an empty chart in its place.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { askPage, wardPage } from './site';
import type { Areas, ClaimProof, Comparison, Connections, Coverage, Corrections, Events, Explanations, FigureProof, Intensity, MethodVersion, Places, Search, Series, Signals, SourceDetail, WardMonths, Wards } from './types';

export type Mode = 'public' | 'preview' | 'sample';
interface Build {
  mode: Mode;
  marker?: string;
  missing: Record<string, string>;
  groups: Record<string, string>;
}

const SAMPLE = process.env.PI_WEB_DATA === 'sample';
const FOLDER = resolve(SAMPLE ? 'fixtures' : (process.env.PI_WEB_DATA ?? 'data'));

function file<T>(name: string): T | null {
  const path = join(FOLDER, `${name}.json`);
  return existsSync(path) ? (JSON.parse(readFileSync(path, 'utf8')) as T) : null;
}

function sample<T>(name: string): T | null {
  return file<{ data: T }>(name)?.data ?? null;
}

const build: Build = SAMPLE
  ? { mode: 'sample', marker: file<{ sample: string }>('wards')?.sample, missing: {}, groups: {} }
  : (file<Build>('build') ??
    (() => {
      throw new Error(`No data in ${FOLDER}. Run \`uv run pi web-data\` first, or set PI_WEB_DATA=sample.`);
    })());

export const MODE = build.mode;
/** Put on every page that is not a public build, so that `pi web-check` can stop it from going live. */
export const MARKER = build.marker;

const read = <T>(name: string, sampleName = name): T | null => (SAMPLE ? sample<T>(sampleName) : file<T>(name));

export const wards = (): Wards | null => read('wards');
export const places = (): Places | null => read('places');
export const signals = (): Signals | null => read('signals');
export const coverage = (): Coverage | null => read('coverage');
export const corrections = (): Corrections | null => read('corrections');
export const sources = (): SourceDetail[] => read<{ sources: SourceDetail[] }>('sources')?.sources ?? [];
export const source = (id: string): SourceDetail | undefined => sources().find((s) => s.source_id === id);
/** The version of a method and who reviewed it. The text comes from `lib/methods.ts`. */
export const methodVersion = (pack: string): MethodVersion | undefined =>
  read<{ methods: MethodVersion[] }>('methods')?.methods.find((m) => m.pack === pack);

/** Every ward in the latest settled month, for one kind of report. */
export function comparison(group: string): Comparison | null {
  const found = read<Comparison>(`comparison-${group}`, 'comparison');
  return found?.measure.measure_group === group ? found : null;
}

/** Every ward in the newest 36 months, for one kind of report. */
export const wardMonths = (group: string): WardMonths | null => read(`months-${group}`);

/** One ward, month by month. */
export function series(code: string): Series | null {
  const found = read<Series>(`series-${code}`, 'series');
  return found?.place.place_id.endsWith(`:${code}`) ? found : null;
}

/** The checked findings about water in one ward, and the sources that nobody has checked yet. */
export function search(code: string): Search | null {
  const found = read<Search>(`search-${code}`, 'search');
  const ward = found?.query.places[0]?.options[0]?.place_id;
  return ward?.endsWith(`:${code}`) ? found : null;
}

/** City works and news about water near one ward. */
export function events(code: string): Events | null {
  const found = read<Events>(`events-${code}`, 'events');
  return found?.place.place_id.endsWith(`:${code}`) ? found : null;
}

/** How to check one stored finding. */
export function proof(claimId: number): ClaimProof | null {
  const found = read<ClaimProof>(`proof-${claimId}`, 'proof');
  return found?.claim.claim_id === claimId ? found : null;
}

/** The proof of every finding that a ward page shows. */
export function proofs(): ClaimProof[] {
  const ids = (wards()?.features ?? []).flatMap((w) => search(w.properties.ward_code)?.claims.map((c) => c.claim_id) ?? []);
  return [...new Set(ids)].flatMap((id) => proof(id) ?? []);
}

/** How to check the monthly figures of one ward, for one kind of report. */
export function figure(code: string, group: string): FigureProof | null {
  const found = read<FigureProof>(`figure-${code}-${group}`, 'figure');
  return found?.place.place_id.endsWith(`:${code}`) && found.measure.measure_group === group ? found : null;
}
export const figures = (): { code: string; group: string; found: FigureProof }[] =>
  (wards()?.features ?? []).flatMap(({ properties: { ward_code: code } }) =>
    groups().flatMap(([group]) => {
      const found = figure(code, group);
      return found ? [{ code, group, found }] : [];
    }),
  );

/** What the findings about one ward are linked to. */
export function connections(code: string): Connections | null {
  const found = read<Connections>(`connections-${code}`, 'connections');
  return found?.nodes.some((n) => n.node_type === 'Place' && n.node_id.endsWith(`:${code}`)) ? found : null;
}

/** What we say when a topic has no figures for a ward: the reason, what is closest, and unverified sources. */
export function gap(topicId: string, code: string): Search | null {
  const found = read<Search>(`gap-${topicId}-${code}`, 'search-not-covered');
  const { places, topics } = found?.query ?? {};
  return topics?.[0]?.topic_id === topicId && places?.[0]?.options[0]?.place_id.endsWith(`:${code}`) ? found : null;
}

/** Every source that was found and that nobody has checked, with a page to go back to. */
export function unverified(): { candidate: Search['candidates'][number]; back: string }[] {
  const all = new Map<number, { candidate: Search['candidates'][number]; back: string }>();
  for (const { properties } of wards()?.features ?? []) {
    const code = properties.ward_code;
    const pages: [string, Search | null][] = [
      [wardPage(code), search(code)],
      ...topics().map(({ topic }): [string, Search | null] => [askPage(topic.topic_id, code), gap(topic.topic_id, code)]),
    ];
    for (const [back, found] of pages) for (const candidate of found?.candidates ?? []) if (!all.has(candidate.candidate_id)) all.set(candidate.candidate_id, { candidate, back });
  }
  return [...all.values()];
}

/** The small areas in and around one ward, for one kind of report. */
export function areas(code: string, group: string): Areas | null {
  const found = read<Areas & { place: { place_id: string } }>(`areas-${code}-${group}`, 'area');
  return found?.place.place_id.endsWith(`:${code}`) && found.measure.measure_group === group ? found : null;
}

/** The checks for a kind of report that stands out in one ward. */
export function explanations(code: string, group: string): Explanations | null {
  const found = read<Explanations>(`explanations-${code}-${group}`, 'explanations');
  return found?.place.place_id.endsWith(`:${code}`) && found.measure.measure_group === group ? found : null;
}

/** Reports about everything except water, for each 1,000 residents: the mean of the last 12 settled months. */
function intensityOf(code: string): number | null {
  const rows = read<Intensity>(`intensity-${code}`, 'intensity')?.rows ?? [];
  const settled = rows.filter((r) => !r.is_provisional).toSorted((a, b) => a.month.localeCompare(b.month));
  const shown = settled.slice(-12).flatMap((r) => (r.per_1000 === null ? [] : [r.per_1000]));
  return shown.length ? shown.reduce((a, b) => a + b, 0) / shown.length : null;
}
let middle: number | null | undefined;
export function intensity(code: string): { ward: number; middle: number } | null {
  if (middle === undefined) {
    const all = (wards()?.features ?? []).flatMap((w) => intensityOf(w.properties.ward_code) ?? []);
    middle = all.toSorted((a, b) => a - b)[Math.floor(all.length / 2)] ?? null;
  }
  const ward = intensityOf(code);
  return ward === null || middle === null ? null : { ward, middle };
}

/** Every topic of the taxonomy, with what people asked for. */
export const topics = (): Coverage['topics'] => coverage()?.topics ?? [];

/** The kinds of report, in the order that the topic pack lists them, with their names. */
export const groups = (): [string, string][] =>
  SAMPLE
    ? (sample<Series>('series')?.series.map((s) => [s.measure.measure_group, s.measure.label]) ?? [])
    : Object.entries(build.groups);
