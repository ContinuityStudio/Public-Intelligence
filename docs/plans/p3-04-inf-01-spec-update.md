# Update Infrastructure Spec with Informal-Settlement Water Group and Reporting-Intensity Measure

| | |
|---|---|
| **Task ID** | P3-04 (blueprint card INF-01) |
| **Phase** | 3 · Pilot Design |
| **Labels** | `tech`, `data-research`, `domain-review` |
| **Blocked by** | — |
| **Unblocks** | INF-02 (Complaint code seed), INF-04 (`m_reporting_intensity`), INF-12 (Fixtures with `WINF` codes) |
| **Size** | Small |
| **File touched** | [domains/infrastructure/question.yaml](../../domains/infrastructure/question.yaml) |
| **Status** | Open |
| **Owner** | _To be assigned_ |

---

## Purpose

Amend the infrastructure specification to add two things that the [infrastructure blueprint](../../domains/infrastructure/BLUEPRINT.md) requires:

1. A new **`informal_settlement_water`** measure group.
2. A new **`reporting_intensity`** measure.

Document the changes clearly and have them reviewed. `question.yaml` is a governance record, so every change must be traceable to evidence.

**Done when:**

- The exact complaint-code strings are listed, and each one has been checked against the live City layer. The PR states the query used and the date checked.
- `uv run pi gates-check` still passes.
- A maintainer approves the PR.

---

## Checklist

- [ ] Review the infrastructure blueprint for requirements
- [ ] Draft spec changes for the informal-settlement water group
- [ ] Define and describe the reporting-intensity measure
- [ ] Share the updated spec for team review
- [ ] Incorporate feedback and finalise the spec

---

## Why this change matters

The current spec counts only three groups: supply failure, network leak and water quality. Informal-settlement water faults use their own codes (`WINF:`, standpipe and tap codes), so **the spec silently leaves them out**. In October 2025 there were 679 `WINF` requests.

The omission compounds a known bias. A City-commissioned study found that formal areas log about **six times** more water and sanitation complaints than informal settlements, even though informal settlements are hit hardest. Without these changes, the worst-served wards would look the most reliable.

The reporting-intensity measure addresses the same problem from the other side. It shows how much a ward reports *in general*, so readers can tell a ward that reports a lot of everything from one that reports a lot of water faults.

Source: [05-infrastructure research](../research/products/05-infrastructure.md), §6 step 2 and §11 changes 1–2.

---

## 1. Requirements from the blueprint

| Requirement | Source |
|---|---|
| Add an `informal_settlement_water` group with `WINF:` codes plus standpipe and tap codes | Blueprint INF-01 |
| Show the group **separately**; never merge it into another group or a single score | Blueprint §1; spec `measures_groups` rule |
| Add a `reporting_intensity` measure: all non-infrastructure requests per 1,000 residents | Blueprint §1, INF-04 |
| Label reporting intensity as a **proxy** wherever it is shown | Blueprint INF-04 |
| Check every code string against the live layer; record the query and date | Blueprint INF-01 |

---

## 2. Draft change: informal-settlement water group

Add a fourth group under `measures_groups`:

```yaml
  informal_settlement_water:
    # Codes checked against the live layer on <YYYY-MM-DD> using <query>.
    - "WINF: <code text>"        # to confirm: list every WINF code found
    - "<Water Standpipes code>"  # to confirm exact string
    - "<Standpipe Leak code>"    # to confirm exact string
    - "<Taps Leaking code>"      # to confirm exact string
```

**How to find the exact strings:**

1. Query the service-request layer for distinct `C3_Complaint_Type` values that start with `WINF` or contain `Standpipe` or `Tap`.
2. Record the count of each code over a recent settled month.
3. Decide for each code whether it is a service failure as residents experience it. Exclude admin and follow-up codes, as the existing groups do.
4. Paste the query, the date checked and the counts into the PR description.

Also update the comment above `measures_groups` so it lists four groups.

---

## 3. Draft change: reporting-intensity measure

Add a new entry under `measures`:

```yaml
  - id: reporting_intensity
    definition: >
      Distinct notifications per ward, per month, per 1,000 residents, for all
      C3 complaint types that are NOT water, sanitation or electricity
      infrastructure (for example refuse, street lights, billing).
    denominator: ward population (same source as reports_per_1000)
    excluded_prefixes: [WAT, WMM, WINF, SEW, SINF, "No Power"]  # to confirm; held in a seed by INF-04
    label: proxy
    use: >
      Shown next to the water rate on every ward view, never alone. The ratio
      water reports ÷ all reports separates "reports a lot in general" from
      "reports water a lot".
```

Add a matching caveat under `caveats_shown_with_every_view`:

```yaml
  - Low report counts may mean under-reporting, not good service. Compare with the reporting-intensity proxy.
```

---

## 4. Related spec updates to consider

| Item | Change |
|---|---|
| `gates.method.evidence` | Note that the informal-settlement group and reporting-intensity baseline are now in the spec, pending expert review |
| `claims_not_allowed` | Add: "Any claim that a ward with few reports has reliable water" |
| `open_decisions` | Add: "Source for an official City informal-settlements boundary layer (only third-party copies found)" |
| `version` / `updated` | Bump to `0.2.0` and set today's date |

---

## 5. Review

| Reviewer | Role | Date | Feedback | Resolved |
|---|---|---|---|---|
| | Maintainer | | | ☐ |
| | Water-services reviewer (if named) | | | ☐ |
| | | | | ☐ |

**PR link:** _

---

## Related

- [Infrastructure blueprint](../../domains/infrastructure/BLUEPRINT.md): INF-01, INF-02, INF-04, INF-12
- [Infrastructure question spec](../../domains/infrastructure/question.yaml)
- [05-infrastructure research](../research/products/05-infrastructure.md)
- [P3-06 Pilot risk register](p3-06-pilot-risk-register.md): risks R2 and D7
- [Project board](../project-board.md): Phase 3, Pilot Design
