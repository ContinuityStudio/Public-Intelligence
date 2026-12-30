/**
 * The answers of the read-only API, saved by `pi web-data` before the build.
 *
 * `null` means that the API has no such answer, for example because nothing is published yet. A page must
 * say so. It must never show a zero or an empty chart in its place.
 */
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import type { Comparison, Coverage, Corrections, Places, Search, Series, Signals, Wards } from './types';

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

/** Every ward in the latest settled month, for one kind of report. */
export function comparison(group: string): Comparison | null {
  const found = read<Comparison>(`comparison-${group}`, 'comparison');
  return found?.measure.measure_group === group ? found : null;
}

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

/** Every topic of the taxonomy, with what people asked for. */
export const topics = (): Coverage['topics'] => coverage()?.topics ?? [];

/** The kinds of report, in the order that the topic pack lists them, with their names. */
export const groups = (): [string, string][] =>
  SAMPLE
    ? (sample<Series>('series')?.series.map((s) => [s.measure.measure_group, s.measure.label]) ?? [])
    : Object.entries(build.groups);
