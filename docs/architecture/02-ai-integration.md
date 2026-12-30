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
  Q[User search query] --> X7[G. Query interpretation]
  X7 --> X6[F. Question agent\ngraph walk, read-only tools]
  MART & CL --> X6
  X6 --> USER[Result page: evidence + tool calls + sources]
  X7 -. no verified match .-> X8[H. Source discovery]
  X8 --> CAND[(candidate sources\nnot yet verified)]
  CAND --> USER
```

| ID | Touchpoint | Zone in → out | Runs | Human in loop |
|---|---|---|---|---|
| A | Document extraction | raw → staged | Batch, on new document | Low-confidence fields only |
| B | Schema mapping suggestions | staged → config | On new source / schema drift | Always (suggestion only) |
| C | Classification / taxonomy coding | staged → harmonised | Batch | Sample audit + low confidence |
| D | Entity-resolution adjudication | harmonised review queue | On demand | Always final say |
| E | Grounded narrative | claims → draft text | Per release | Always before publish |
| F | Question agent | graph + marts + claims → result | Interactive | User sees tool calls and sources |
| G | Query interpretation | free text → place, topic, time, intent | Interactive, every search | Gold set audit; gazetteer decides |
| H | Source discovery | query → candidate sources | Interactive, when no verified match | Every candidate is reviewed before use as evidence |

Since the search-first decision (`00` §1.1), F, G and H run on every search. They are the user-facing path, so their evals gate releases like E does.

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

Assembles the result for every search, after G has resolved the query. It retrieves by walking the knowledge graph (GraphRAG, `01` §5.8) from the resolved Place and Topic nodes, then reads values from marts and claims.

- **Code reads the evidence, the model only writes (decided 30 December 2026, AI-04).** Once G has resolved a query, its places, topics, period and intent fix what to read, so no model chooses tools. The same query always gives the same claims, and text on a web page cannot change them. The reads are `check_coverage`, `get_claims`, `get_candidates` and `walk_graph` (`ai/agent/assemble.py`). Open questions that need several steps can bring model-chosen tools back later, behind the same evals.
- The model sees the claims and nothing else: not the candidates, not their pages, not the query. Its summary is optional, and without one the claims are shown as they are.
- Every answer returns: the tool calls made, the graph path, the result tables, and source IDs. The UI shows them as the evidence chain.
- Any prose follows the same rules as E (`ai/narrative/validate.py`): every sentence cites exactly one claim, and its numbers must be in that claim. A draft that breaks a rule goes back at most twice; then no summary is shown. The label reads *machine-drafted, not reviewed by an editor*. Candidate sources are listed, never summarised into the answer.
- When the walk finds no claim that meets the coverage bar (`03` §6.1), the result is the *not covered yet* page (`03` §6.2), not a generated answer.
- No access to suppressed or non-public tiers.
- Refusal handling: check `stop_reason` before reading content; configure server-side fallbacks.

### G. Query interpretation

Turns free text into a structured query. It does not answer the question.

- Output schema (structured outputs): `places[]` (text as typed), `topics[]`, `period` (start, end or `latest`), `intent` (`overview | trend | comparison | money | sources`), `ambiguities[]`.
- The model proposes; code decides. Place strings resolve through the gazetteer (`01` §5.6) and topic strings through the topic taxonomy (`01` §5.7). A string that matches nothing is reported as unresolved, never guessed.
- Ambiguity is shown to the user ("Did you mean Ward 87 or the Khayelitsha suburb?"), not settled silently.
- Places outside the pilot area resolve to a *not covered yet* page with the reason.
- Taxonomy and gazetteer summaries go in the cached part of the prompt; only the query varies.

### H. Source discovery

Runs when G resolves a query but the graph has no verified evidence for it, or only thin evidence.

- Searches an allowlist of domains: `pi_platform/candidates/allowlist.yaml`. A host that is not on it is never fetched, and neither is a redirect to one.
- Live-fetch policy (SEED-05, decided 30 December 2026):
  - Obey robots.txt. If it cannot be read, do not fetch.
  - At most one request every 2 seconds per host and 5 per search, with a clear user agent.
  - Public pages only. No logins, forms, paywalls or CAPTCHAs. If a site's terms forbid automated access, remove it from the allowlist.
  - Keep one snapshot of each page in the raw zone, for reviewers only.
  - Before verification, users see the link, title, publisher, date found and an excerpt of up to 300 characters. No numbers from the page appear in an answer.
- For each result: URL, title, publisher, and a snapshot written to object storage. The record goes to the candidate source store (`01` §1.1).
- **It runs as a command, not inside a search (decided 30 December 2026, AI-05).** `pi candidates find "electricity in Khayelitsha"`, or `--requested 10` for the gaps that most people asked for. The City's portal asks for 60 seconds between requests, so a reader cannot wait for it, and the public API stays read-only.
- **Portals first, the model second.** Data portals have a search of their own, listed under `catalogues` in the allowlist. `--web` adds the model's web search, limited to the same domains. We fetch every page ourselves under the rules above, and nothing that the model writes is used.
- Only the names of the topic and the place leave our system, never the text that a person typed.
- The model may say why a candidate looks relevant. It may not extract numbers from it into the answer, and it may not merge it with verified evidence.

## 4. Model configuration

| Touchpoint | Default model | Effort | Mode |
|---|---|---|---|
| A Extraction | `claude-opus-5-5` | medium | Batch API for backfill, sync for new docs |
| B Mapping | `claude-opus-5-5` | high | Sync |
| C Classification | `claude-opus-5-5` | low | Batch |
| D ER notes | `claude-opus-5-5` | low | Sync |
| E Narrative | `claude-opus-5-5` | high | Sync, streaming |
| F Agent | `claude-opus-5-5` | medium | Sync, no tools |
| G Query interpretation | `claude-opus-5-5` | low | Sync, structured outputs |
| H Source discovery | `claude-opus-5-5` | low | Sync, tool use |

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
| F | 50+ questions with the expected state and claims (`ai/evals/search/answers.yaml`) | Answer correctness, source citation rate, unverified material in answers (must be 0) | Hard gate on unverified material; no regression otherwise |
| G | 200+ Cape Town queries with expected place, topic, period and intent, including misspellings and other languages | Resolution accuracy, wrongly resolved places (must be near 0; unresolved is acceptable) | No regression > 2 pts |
| H | 50+ queries with known relevant and irrelevant sources | Share of candidates a reviewer accepts, off-allowlist fetches (must be 0) | Hard gate on allowlist |

Prompt or model changes are PRs; the eval suite runs on every PR touching `ai/`. Query interpretation (G) runs with `pi eval search`:

- `--mode rules` scores the keyword interpreter, which is also the fallback when the model is off or a call fails. It is the baseline.
- `--mode recorded` replays saved responses and is what CI runs. The first recordings are written by hand to test the code path, so scores on them say nothing about the model.
- `--mode live --record` calls the model and saves real responses. Run it before G goes public and after every prompt or model change.

Source discovery (H) runs with `pi eval discovery`. It replays recorded portal answers for the queries of the G gold set, adds pages that the rules forbid, and fails on one request off the allowlist. The labels in `ai/evals/search/discovery.yaml` say which datasets fit which topic. `pi candidates list` shows the share that real reviewers accepted.

## 7. What AI is not used for

- Filling missing values or imputing measurements.
- Producing indicator values (all numbers come from deterministic SQL/Python).
- Deciding entity links, conflict resolutions or thresholds.
- Assigning scores to communities (board section 11).
- Inferring health status, intent or wrongdoing.
- Answering a search from its own knowledge. A search with no covered evidence gets the *not covered yet* page.
- Turning unverified candidate sources into findings.
- Resolving places or topics on its own. The gazetteer and topic taxonomy decide.
- Labelling a place as underserved, or suggesting a fix for a gap (`03` §10).
- Saying that an intervention caused a change (`03` §10.1).
- Adding its own hypotheses to the claims store (`03` §8.1).

## 8. Sovereign AI route (ARCH-05, decided 30 December 2026)

The manifesto asks for less dependence on foreign AI providers. This is a long-term route, not Phase 1 work. The evals decide each step.

- **One interface.** All calls go through `ai/client.py`. New backends are added behind it, and every backend writes the same log fields.
- **Switching rule.** A route changes model only when the new one passes that route's golden set (§6) without regression. Sovereignty never lowers a gate.
- **Order.** C (classification) and A (extraction) first: high volume, and errors are caught by review. Then G. E (narrative) and F (agent) come last.
- **Local control** means all of these: we can run the model on hardware that we or a South African partner control; we hold the weights and the keys; prompts and logs stay in South Africa; and the service keeps working if a foreign provider stops. A server in South Africa is not enough on its own.
- **If a provider is unavailable,** search still works without AI: places and topics resolve through the gazetteer and taxonomy, and verified claims are shown without generated text.
- **Languages.** Grow the isiXhosa and Afrikaans queries in the touchpoint G golden set first, and report their accuracy separately. A model that is good only in English does not pass.
