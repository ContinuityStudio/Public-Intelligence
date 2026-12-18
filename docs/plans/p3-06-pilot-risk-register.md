# Write Risk Register for the Pilot

| | |
|---|---|
| **Task ID** | P3-06 |
| **Phase** | 3 · Pilot Design |
| **Labels** | `org`, `research` |
| **Blocked by** | P3-02 (Pilot brief) |
| **Feeds** | P3-07 (Pilot costing), P4-10 (Funding proposal pack) |
| **Status** | Not started |
| **Owner** | _To be assigned_ |

---

## Purpose

Compile a risk register for the pilot that covers data, privacy, reputation and misuse risks. Give every risk an owner and a mitigation. All partners must review and agree the register.

**Done when:** each risk has an owner and a mitigation, and all partners have agreed the register.

---

## Checklist

- [ ] Identify key risk categories (data, privacy, reputation, misuse)
- [ ] List specific risks under each category
- [ ] Assign an owner and a mitigation for each risk
- [ ] Share the draft with partners for review
- [ ] Incorporate feedback and finalise the register

---

## How to read the register

**Likelihood** and **impact** are each rated Low (1), Medium (2) or High (3). **Rating** = likelihood × impact.

| Rating | Level | Response |
|---|---|---|
| 6–9 | High | Mitigate before public release |
| 3–4 | Medium | Mitigate during the pilot and monitor monthly |
| 1–2 | Low | Accept and review at each phase gate |

**Owners** are listed by role until names are confirmed. Roles: Project lead, Data lead, Method reviewer, Communications lead, Partnerships lead.

> The risks below assume the leading candidate, **Cape Town water ward reliability**. Most come from the safety, data and sustainability notes in [domains/infrastructure/question.yaml](../../domains/infrastructure/question.yaml). Revise them if P3-01 selects a different pilot.

---

## Risk Register (draft)

### A. Data risks

| ID | Risk | L | I | Rating | Mitigation | Owner |
|---|---|---|---|---|---|---|
| D1 | No agreed ward population source, so per-1,000 rates cannot be calculated | 3 | 3 | 9 | Decide the source in P3-03; publish raw counts only until it is decided | Data lead |
| D2 | Wards mix 2021 and 2026 boundaries, so some reports land in the wrong ward | 3 | 2 | 6 | Find the switch date, or derive wards from coordinates; document the choice | Data lead |
| D3 | Recent months are incomplete because the City back-fills coordinates and completion dates | 3 | 2 | 6 | Mark the last 3 months as provisional in every view | Data lead |
| D4 | Completion recording fell from about 97% to about 80%, so closure times are unreliable | 3 | 2 | 6 | Keep the closure measure experimental; ask the City to explain the drop | Method reviewer |
| D5 | The City changes or removes the data layer without notice | 2 | 3 | 6 | Pin the source by item ID, check the schema on every run, alert on change | Data lead |
| D6 | Duplicate notifications inflate counts (about 6% of rows repeat an ID) | 3 | 1 | 3 | Deduplicate on Notification, keeping the latest change | Data lead |
| D7 | Complaint codes are grouped wrongly, so measures do not match what residents experience | 2 | 2 | 4 | Water-services expert reviews the grouping before release | Method reviewer |

### B. Privacy risks

| ID | Risk | L | I | Rating | Mitigation | Owner |
|---|---|---|---|---|---|---|
| P1 | Report coordinates can point to a single home | 3 | 3 | 9 | Publish ward and H3 grid aggregates only; never publish points | Data lead |
| P2 | Small counts allow people to guess who reported | 2 | 3 | 6 | Suppress any cell with fewer than 5 reports | Data lead |
| P3 | City staff or work centres are identified and blamed | 1 | 3 | 3 | Never name staff or work centres | Communications lead |
| P4 | Raw data with coordinates leaks from project storage | 1 | 3 | 3 | Restrict access to raw data; keep it out of public repositories | Project lead |

### C. Reputation risks

| ID | Risk | L | I | Rating | Mitigation | Owner |
|---|---|---|---|---|---|---|
| R1 | Reports are read as outages, so the project appears to overstate failures | 3 | 3 | 9 | Show "reports measure what people reported" with every view | Communications lead |
| R2 | Areas that under-report (cost, trust, access) appear more reliable than they are | 3 | 2 | 6 | Publish a source-bias section on the methods page (P3-05) | Method reviewer |
| R3 | The City sees the pilot as hostile and refuses to engage | 2 | 3 | 6 | Brief the City before release; share the method and invite comment | Partnerships lead |
| R4 | A published figure is wrong and must be withdrawn | 2 | 3 | 6 | Pass all five gates before release; keep a public corrections log | Project lead |
| R5 | The pilot stops after funding ends and the public view goes stale | 2 | 2 | 4 | Plan upkeep in the budget (about 4 hours a month); date-stamp every view | Project lead |

### D. Misuse risks

| ID | Risk | L | I | Rating | Mitigation | Owner |
|---|---|---|---|---|---|---|
| M1 | Ward figures are used to rank or stigmatise communities | 2 | 3 | 6 | Publish no rankings or scores; state this in the terms of use | Communications lead |
| M2 | Figures are used to claim a cause (neglect, politics) that the data cannot show | 2 | 3 | 6 | Publish only allowed claim types; causes need human review | Method reviewer |
| M3 | The closure-rate drop is quoted as proof of poor City performance | 2 | 2 | 4 | Label the measure experimental and explain why | Communications lead |
| M4 | Charts are taken out of context during election campaigns | 2 | 2 | 4 | Attach caveats and source to every chart and download | Communications lead |

---

## Summary

| Level | Count | IDs |
|---|---|---|
| High (6–9) | 13 | D1–D5, P1–P2, R1–R4, M1–M2 |
| Medium (3–4) | 7 | D6–D7, P3–P4, R5, M3–M4 |
| Low (1–2) | 0 | — |

---

## Partner Review

| Partner | Date shared | Feedback summary | How it was addressed |
|---|---|---|---|
| Next Gen Collective | | | |
| ContinuityOS | | | |
| | | | |

---

## Agreement

| Name | Organisation | Role | Date | Agreed |
|---|---|---|---|---|
| | | | | ☐ |
| | | | | ☐ |
| | | | | ☐ |

**Review cycle:** monthly during the pilot, and at each phase gate.

**Final location of this register:** _link to shared folder_

---

## Related

- [P3-01 Pilot selection decision](p3-01-pilot-selection-decision.md)
- [P3-02 Pilot brief](p3-02-pilot-brief.md)
- [Project board](../project-board.md): Phase 3, Pilot Design
- [Infrastructure question spec](../../domains/infrastructure/question.yaml)
