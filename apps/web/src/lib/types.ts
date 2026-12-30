/** The API answers that the pages use. The full definitions are in serving/api/models.py and screens.py. */
export interface Shown {
  state: 'shown';
  value: number;
  provisional: boolean;
}
export type Cell = Shown | { state: 'hidden'; reason: string } | { state: 'missing'; reason: string };
export type Band = 'above' | 'within' | 'below';
export type Epistemic = 'known' | 'estimated' | 'reported';

export interface Place {
  place_id: string;
  place_type: string;
  name: string;
}
export interface Topic {
  topic_id: string;
  label: string;
}
export interface Period {
  start: string;
  end: string;
}
export interface Source {
  source_id: string;
  title: string;
  publisher: string;
  url: string;
  licence: string;
  evidence_kind: string;
}
export interface Dates {
  start: string;
  end: string;
  fetched: string | null;
}
export interface Finding {
  sources: Source[];
  dates: Dates;
  coverage: { place_id: string | null; boundary_vintage: string; note: string };
  definitions: string[];
  limitations: string[];
  confidence: 'low' | 'medium' | 'high';
}
export interface Measure {
  measure_group: string;
  label: string;
  nature: 'measure' | 'proxy' | 'experimental';
}

export interface WardPoint {
  place: Place;
  reports: Cell;
  expected: number | null;
  ratio: Cell;
  low: number | null;
  high: number | null;
  band: Band | null;
}
export interface Comparison extends Finding {
  measure: Measure;
  period: Period;
  wards: WardPoint[];
}

export interface MonthPoint {
  month: string;
  reports: Cell;
  ratio: Cell;
  range: { low: number; expected: number; high: number } | null;
  no_range_reason: string | null;
  band: Band | null;
}
export interface Series extends Finding {
  place: Place;
  series: { measure: Measure; epistemic: Epistemic; months: MonthPoint[] }[];
  method_url: string;
}

export interface Signal {
  place: Place;
  measure: Measure;
  direction: Band;
  since: string;
  in_words: string;
  epistemic: Epistemic;
  period: Period;
  points: Cell[];
  query: string;
}
export interface Signals {
  rule: string;
  signals: Signal[];
  note: string | null;
  sources: string[];
  limitations: string[];
}

export interface Coverage {
  topics: { topic: Topic; covered_places: number; places: number; missing: string[]; requests: number }[];
  rows: { topic_id: string; topic: string; place_id: string; place: string; covered: boolean; missing: string[] }[];
}
/** A source of the registry, with what we read from it. */
export interface SourceDetail extends Source {
  licence_status: 'allowed' | 'permission_granted' | 'permission_pending' | 'not_reviewed';
  licence_note: string;
  legal_basis: string;
  updated: string;
  geography: string;
  time_detail: string;
  personal_data: 'none' | 'indirect' | 'yes';
  fields: string[];
  notes: string;
  fetched: string | null;
}
export interface MethodVersion {
  pack: string;
  version: string;
  updated: string;
  status: string;
  reviewed_by: string | null;
  sources: string[];
}
export interface Corrections {
  total: number;
  corrections: { corrected_at: string; claim_id: number; was: string; now: string; reason: string }[];
}

type Point = [number, number];
export interface Wards {
  source: { title: string; publisher: string; url: string; licence: string };
  note: string;
  features: {
    id: string;
    properties: { ward_code: string; name: string };
    geometry: { coordinates: Point[][][] };
  }[];
}

export interface Places {
  suburbs: { place: Place; slug: string; wards: Place[] }[];
  shared_names: { name: string; slug: string; places: Place[] }[];
}

export interface Claim extends Finding {
  claim_id: number;
  epistemic: Epistemic;
  text: string;
  values: Record<string, string | number>;
  release: string;
}
/** The parts that a claim's proof and a monthly figure's proof share. */
export interface ProofParts {
  review: 'not_reviewed' | 'reviewed';
  steps: { step: string; label: string; records: Cell }[];
  steps_period: Period | null;
  parts: { part: 'figure' | 'measure' | 'records' | 'missing'; title: string; note: string }[];
  method_url: string;
}
export interface ClaimProof extends ProofParts {
  claim: Claim;
  versions: { claim_id: number; text: string; release: string; created_at: string; reason: string | null }[];
  rows: Record<string, string | number | boolean | null>[];
}
export interface FigureProof extends ProofParts, Finding {
  place: Place;
  measure: Measure;
  epistemic: Epistemic;
  rows: { month: string; reports: Cell; expected: number | null; range_low: number | null; range_high: number | null; ratio: Cell }[];
}

/** A source that nobody has checked. Never show it among findings. */
export interface Candidate {
  candidate_id: number;
  url: string;
  title: string | null;
  publisher: string | null;
  found_at: string;
  label: string;
}
export interface Search {
  query: { places: { options: Place[] }[]; topics: Topic[] };
  not_covered_yet: { reason: string; nearest: { topic_id: string; topic: string; place_id: string; place: string }[]; requests: number } | null;
  claims: Claim[];
  limitations: string[];
  conflicts: { conflict_id: string; between: string[] }[];
  candidates: Candidate[];
}

/** Something that was announced near a place. It is not a finding, and not evidence for one. */
export interface PlaceEvent {
  event_id: string;
  start: string;
  end: string | null;
  headline: string;
  publisher: string;
  url: string;
  place: Place;
}
export interface Events {
  place: Place;
  events: PlaceEvent[];
  candidates: (PlaceEvent & { label: string })[];
  note: string;
  limitations: string[];
}

/** What the findings about a place are linked to. Every link has its proof. */
export interface Connections {
  title: string;
  nodes: {
    node_id: string;
    node_type: string;
    label: string;
    note: string | null;
    column: 'reports' | 'place' | 'records';
    state: 'checked' | 'not_verified' | 'missing';
  }[];
  links: {
    link_id: string;
    src_id: string;
    dst_id: string;
    link_type: string;
    in_words: string;
    why: string;
    sources: Source[];
    fetched: string | null;
    does_not_show: string;
    origin: 'generated' | 'curated';
  }[];
  left_out: number;
  limitations: string[];
  candidates: Candidate[];
}

/** How much a ward reports to the City about everything else. A proxy: it never stands alone. */
export interface Intensity extends Finding {
  rows: { month: string; per_1000: number | null; is_provisional: boolean }[];
}

/** Reports by small area, for one ward and one kind of report. Settled months only. */
export interface Areas extends Finding {
  measure: Measure;
  period: Period;
  located_share: number;
  cells: { cell: string; outline: [number, number][]; reports: Cell; crosses_ward_boundary: boolean }[];
}

export type Verdict = 'supported' | 'not_supported' | 'cannot_tell' | 'missing';
/** What fixed checks say about a kind of report that stands out. They never state a cause. */
export interface Explanations extends Finding {
  /** Null until an expert has approved the rules and the wording. */
  reviewed_by: string | null;
  /** A draft that the reader edits and sends. Null when no record is missing or nobody has checked the text. */
  record_request: { text: string; send_url: string; reviewed: boolean } | null;
  place: Place;
  measure: Measure;
  period: Period;
  checks: {
    check_id: string;
    question: string;
    verdict: Verdict;
    verdict_label: string;
    finding: string;
    compared_with: string | null;
    line: Cell[];
    other_line: Cell[];
    needed: string | null;
  }[];
}

export type Mark = Band | 'provisional' | 'hidden' | 'missing';
/** Every ward in every month. The lists of a ward have one entry for each month. */
export interface WardMonths extends Finding {
  measure: Measure;
  months: string[];
  provisional: boolean[];
  wards: { place: Place; marks: Mark[]; reports: (number | null)[]; ratios: (number | null)[] }[];
}
