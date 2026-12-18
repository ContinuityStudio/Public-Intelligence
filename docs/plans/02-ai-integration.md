# 02 — AI Integration

Where AI runs in the pipeline, what it is allowed to produce, and how its output is checked.

Board constraints that drive this design (sections 14, 15):
- Distinguish editorial judgement from machine-generated inference.
- Do not let a model invent missing evidence.
- Do not let a model convert a weak association into a confident accusation.
- Keep observation, association and explanation separate.

## 1. Principle: AI is a transform, not a source

AI output is treated like any other transformation step:
- It reads from a zone, writes to the next zone.
- It has a version (`model_id`, `prompt_version`, `schema_version`).
- Its output rows carry provenance back to the input spans.
- It is tested in CI against golden sets.
- It never writes directly to `domain` marts or to published claims without a validator pass.

## 2. AI touchpoints in the pipeline

```mermaid
flowchart LR
  RAW[(raw\nPDF / HTML / text)] --> X1[A. Document extraction]
  X1 --> STG[(staged)]
  STG --> X2[B. Schema mapping suggestions]
  X2 -. human approves .-> CFG[mapping config in repo]
  STG --> X3[C. Classification / taxonomy coding]
  X3 --> HAR[(harmonised)]
  HAR --> X4[D. Entity-resolution adjudication]
  X4 -. review queue .-> HAR
  HAR --> MART[(domain marts)]
  MART --> CL[(claims store)]
  CL --> X5[E. Grounded narrative]
  X5 --> VAL{Validator}
  VAL -->|pass| REV[Editorial review]
  VAL -->|fail| X5
  REV --> PUB[Published finding]
  MART & CL --> X6[F. Question agent\nread-only tools]
  X6 --> USER[Answer + query + sources]
```

| ID | Touchpoint | Zone in → out | Runs | Human in loop |
|---|---|---|---|---|
| A | Document extraction | raw → staged | Batch, on new document | Low-confidence fields only |
| B | Schema mapping suggestions | staged → config | On new source / schema drift | Always (suggestion only) |
| C | Classification / taxonomy coding | staged → harmonised | Batch | Sample audit + low confidence |
| D | Entity-resolution adjudication | harmonised review queue | On demand | Always final say |
| E | Grounded narrative | claims → draft text | Per release | Always before publish |
| F | Question agent | marts + claims → answer | Interactive | User sees query and sources |

## 3. Touchpoint details

### A. Document extraction

Inputs: budget books, audit reports, tender documents, permit/compliance PDFs, curriculum module descriptors.

Method:
1. Parse PDF to page text + layout (pdfplumber / PyMuPDF). Tables via a table extractor first; AI only where deterministic parsing fails.
2. Send page ranges to Claude with a JSON schema per document type, using structured outputs (`output_config.format`).
3. Each extracted field must include a `source_span`: `{page, char_start, char_end}` or quoted text. The validator re-finds the quoted text in the page text; no match → field rejected.
4. Numeric fields re-parsed by code from the quoted span, not trusted from the model output.

Notes on the API:
- Structured outputs and the Citations feature cannot be combined in one request. Use structured outputs with an explicit `quote` field per value, then verify quotes by string match in code.
- Backfills (thousands of pages) go through the Message Batches API (asynchronous, 50% cost).
- Put the fixed schema and instructions first in the prompt and mark them for prompt caching; only the page content varies.

Output table:

```sql
extracted_field(
  doc_id, page, field_path, value_text, value_parsed jsonb,
  quote, quote_verified bool, confidence text,
  model_id, prompt_version, run_id
)
```

### B. Schema mapping suggestions

When a new source or a drifted schema arrives, the model proposes a mapping from source columns to the domain's canonical fields with a reason per column. Output is a pull request to `domains/<x>/mappings/<source>.yaml`. Nothing runs from the suggestion until merged.

### C. Classification and taxonomy coding

| Domain | Taxonomy | Input |
|---|---|---|
| Civic (04) | CPV or UNSPSC procurement codes | Tender titles + descriptions |
| Curriculum (18) | ESCO / O*NET skills, own competency taxonomy | Learning outcomes, job adverts |
| Economic (08) | Occupation codes (ISCO) | Job titles |
| ClearSkies (12) | Facility / industry type | Permit descriptions |
| Food (10) | Retailer type (supermarket, informal, convenience) | Business names, OSM tags |

Method:
- Taxonomy loaded into the cached system prompt, or for large taxonomies, candidate codes retrieved first with embeddings (pgvector), then the model picks among top-k candidates with a reason.
- Output: `code`, `confidence` (`high|medium|low`), `reason`, `candidates_considered`.
- Low confidence → review queue. Random 2–5% sample of high confidence → audit to measure precision.

### D. Entity-resolution adjudication

Splink makes the decision. For pairs in the uncertain band, the model writes a short note comparing the records ("same registration number, different trading name"). A reviewer decides. The model never writes to `entity_link` directly.

### E. Grounded narrative

This is the highest-risk use. Design:

1. **Input is only the claims store**, never raw tables. Each claim already has: `claim_id`, `level` (observation / association / explanation), `statement_template`, `values`, `evidence_ids`, `confidence`, `limitations`.
2. The model writes prose where **every sentence cites `claim_id`s** in a machine-readable marker, e.g. `[[c:1842]]`.
3. Validator checks:
   - Every sentence has ≥1 claim marker.
   - Every number in the text appears in the cited claim's values (normalised for rounding and units).
   - Sentence level ≤ cited claim level. A sentence citing only association claims cannot use causal verbs. Implement as a classifier pass plus a blocklist per level (`caused`, `led to`, `because of`, `corruption`, `fraud`, `negligence`, `discrimination` require an explanation-level claim with editorial sign-off).
   - Limitations attached to cited claims appear in the output.
4. Failures are returned to the model with the specific violation; max 2 retries; then to human.
5. Published text is labelled `machine-drafted, editor-reviewed` with reviewer ID in the audit log.

### F. Question agent

For researchers and journalists who want to ask ad hoc questions.

- Tools exposed to the model (read-only):
  - `list_indicators(domain)` — returns indicator contracts
  - `query_metric(metric, dims, filters)` — runs against a semantic layer (dbt metrics / Cube), not free SQL
  - `get_claims(filters)`
  - `get_source(source_id)` — returns registry metadata, licence, coverage
- Every answer returns: the tool calls made, the result tables, and source IDs. The UI shows them.
- No access to suppressed or non-public tiers.
- Use the Tool Runner from the Anthropic SDK with `strict: true` tools; `tool_choice` `auto` (forced tool choice is rejected on `claude-opus-5-5`).
- Refusal handling: check `stop_reason` before reading content; configure server-side fallbacks.

## 4. Model configuration

| Touchpoint | Default model | Effort | Mode |
|---|---|---|---|
| A Extraction | `claude-opus-5-5` | medium | Batch API for backfill, sync for new docs |
| B Mapping | `claude-opus-5-5` | high | Sync |
| C Classification | `claude-opus-5-5` | low | Batch |
| D ER notes | `claude-opus-5-5` | low | Sync |
| E Narrative | `claude-opus-5-5` | high | Sync, streaming |
| F Agent | `claude-opus-5-5` | medium | Streaming, tool use |

Cost levers to evaluate later, measured against the eval suite before switching: `claude-sonnet-5-5` or `claude-haiku-5-5` for high-volume classification (C) and extraction (A); lower effort per route. Decide per route from measured precision, not by default.

All calls through one wrapper `ai/client.py` that logs: model, prompt version, input hash, output, token usage, latency, stop reason, run ID. This log is part of the audit trail (board section 15).

## 5. Data protection in prompts

- Only data from `sensitivity: public` sources, or data that passed the privacy filter, goes into prompts.
- No personal data fields in prompts unless the domain has a recorded legal basis and the field is required.
- Prompts and outputs stored in the audit log with the same access tier as their input data.

## 6. Evaluation

`ai/evals/<domain>/<touchpoint>/` holds golden sets:

| Touchpoint | Golden set | Metric | CI gate |
|---|---|---|---|
| A | 50–200 hand-labelled pages per document type | Field-level precision/recall, quote verification rate | No regression > 2 pts |
| C | 300+ labelled items per taxonomy | Top-1 accuracy, calibration of `confidence` | No regression > 2 pts |
| E | 30+ claim sets with reference violations | Validator pass rate, causal-language violations (must be 0), unsupported numbers (must be 0) | Hard gate |
| F | 50+ questions with expected tool calls and answers | Answer correctness, source citation rate | No regression |

Prompt or model changes are PRs; the eval suite runs on every PR touching `ai/`.

## 7. What AI is not used for

- Filling missing values or imputing measurements.
- Producing indicator values (all numbers come from deterministic SQL/Python).
- Deciding entity links, conflict resolutions or thresholds.
- Assigning scores to communities (board section 11).
- Inferring health status, intent or wrongdoing.
