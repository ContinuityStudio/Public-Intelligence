# Blueprint template

A blueprint is the entry point for anyone who wants to help build one product (or the shared
platform). It answers five questions for a newcomer:

1. What is this product for?
2. How far along is it?
3. What can I pick up today?
4. How do I know my work is done?
5. What must I never do?

A blueprint does **not** repeat the plan or the research. It links to them. If a fact is in
`docs/plans/products/` or `docs/research/products/`, link to it rather than copying it, so the
two never drift apart.

## Where blueprints live

| Blueprint | Path |
|---|---|
| Each product | `domains/<product>/BLUEPRINT.md`, next to that product's `question.yaml` |
| Shared platform | `pi_platform/BLUEPRINT.md` |
| This template | `docs/blueprints/TEMPLATE.md` |

## How to write one

Copy everything below the line into the new file. Fill in every section. If a section does not
apply yet, write "None yet" and say why. Do not delete the section.

Work package IDs use a short product prefix and never get reused:
`INF` infrastructure, `CIV` civic spending, `HOU` housing, `HEA` healthcare access, `ECO` economic
opportunity, `EDU` education equity, `FOO` food access, `SVI` social vulnerability, `CSK`
ClearSkies, `CUR` curriculum and labour market, `PLT` shared platform.

Each work package becomes one GitHub issue with the same ID in its title, for example
`INF-03: Build m_water_fault_reports`.

---

```markdown
# <NN> <Product name>: blueprint

> <The product question, as written in question.yaml.>
>
> In plain words: <the plain_question from question.yaml>

| | |
|---|---|
| Status | Research ✔ · Plan ✔ · Code: none / partial / MVP · Release: none / private / public |
| Readiness tier | Ready · Ready after platform work · Plan only · Blocked by design |
| Plan | `docs/plans/products/<NN>-<product>.md` |
| Research | `docs/research/products/<NN>-<product>.md` |
| Question and gates | `domains/<product>/question.yaml` |
| Maintainer | <GitHub handle, or "wanted"> |
| Domain reviewer | <role needed, plus name or "wanted"> |

## 1. What we are building first

Two to five sentences. Describe the first version only: what a user sees, for which area and which
period. Say what is deliberately left out of it.

## 2. Gates

Copy the status of each of the five gates from `question.yaml`, with one line on what blocks it.
Contributors cannot sign gates. Named reviewers sign them (see `GOVERNANCE.md`).

| Gate | Status | Blocked by |
|---|---|---|
| Data | | |
| Method | | |
| Value | | |
| Safety | | |
| Upkeep | | |

## 3. Depends on

Shared platform work and other products' contracts that this product needs. Give work package IDs
and contract versions.

| Needs | From | Status |
|---|---|---|

## 4. Publishes

The indicator contracts this product will publish for other products, and who consumes them.
A contract is a table plus its unit, area, period, definition, confidence and licence.

| Contract | Version | Consumed by | Status |
|---|---|---|---|

## 5. Where the code goes

A short tree of the files this product owns, and which shared folders it touches. Mark files that
exist today with ✔.

## 6. Work packages

One table row per package. Details for each package follow below the table.

| ID | Title | Skill | Size | Blocked by | Status |
|---|---|---|---|---|---|

Skill tags: `python`, `dbt`, `geo`, `frontend`, `data-research`, `docs`, `domain-review`.
Size: **S** (under a day), **M** (a few days), **L** (a week or more; split it before starting
if you can). Mark packages that suit a first contribution with ⭐.

For each package:

### <ID>: <title>

- **Goal:** one sentence.
- **Touches:** files or folders.
- **Done when:** checks a reviewer can run. Prefer a test, a dbt test or a CLI command over prose.
- **Notes:** links to the plan or research section that explains why.

## 7. Rules for this product

The claims and AI limits that every PR must respect. Copy `claims_not_allowed` from
`question.yaml`, plus any product-specific privacy rule. Reviewers reject PRs that break these.

## 8. Data access

| Source | Registry id | Open? | Licence status | Fixture in repo? |
|---|---|---|---|---|

Rules for every product:
- Never commit raw downloads. `data/` is git-ignored.
- Fixtures are small extracts of **open** sources only, under `tests/fixtures/`.
- Restricted, paid or "terms forbid" sources never go into the repo, not even as fixtures.
- A new source needs a registry entry with a licence before any code fetches it.

## 9. Done when (first version)

The exit criteria for the first version, as a checklist.

## 10. Not for contributors (maintainer tasks)

Work that needs a named person: talking to the data publisher, signing gates, user interviews,
legal checks. These are listed so contributors know why something is stuck.

## 11. Open questions

Link to `open_decisions` in `question.yaml`. Add anything a contributor could help research.
```
