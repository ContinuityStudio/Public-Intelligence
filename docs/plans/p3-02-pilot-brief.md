# Draft and Agree Pilot Brief

| | |
|---|---|
| **Task ID** | P3-02 |
| **Phase** | 3 · Pilot Design |
| **Labels** | `research`, `tech` |
| **Blocked by** | P3-01 (Pilot selection decision) |
| **Unblocks** | P3-06 (Risk register), P3-07 (Pilot costing), P4-10 (Funding proposal pack) |
| **Status** | Not started |
| **Owner** | _To be assigned_ |

---

## Purpose

Write a one to two page brief for the chosen pilot. It must cover the research question, data sources, method, expected outputs, user groups, risks and success measures. Circulate the draft to partners and reach agreement on its content.

**Done when:** the brief is one to two pages long, every partner has agreed to it in writing, and the agreed version is stored in the shared project documentation.

---

## Checklist

- [ ] Draft the pilot brief, including all required sections
- [ ] Share the draft with all partners for review
- [ ] Collect and address partner feedback
- [ ] Revise and finalise the brief
- [ ] Obtain explicit agreement from all partners
- [ ] Store the agreed brief in the shared project documentation

---

## Pilot Brief (draft)

> The draft below assumes the leading candidate, **Cape Town water ward reliability**. Confirm it against the P3-01 decision before circulating. Most details come from [domains/infrastructure/question.yaml](../../domains/infrastructure/question.yaml).

### 1. Research question

**Formal:** How often do residents in each City of Cape Town ward report water supply failures and pipe leaks, how is that changing, and how quickly are those reports closed?

**Plain language:** Is water in my ward less reliable than elsewhere in Cape Town, is it getting better or worse, and how fast does the City close the reports?

### 2. Scope

| Item | Value |
|---|---|
| Area | City of Cape Town metropolitan municipality |
| Unit | Ward (116 wards, 2021 delimitation) |
| Period | Monthly, January 2023 to the latest settled month |
| Settled data | Months older than 3 months; newer months are marked provisional |

### 3. Data sources

| Source | Publisher | Use | Status |
|---|---|---|---|
| Service requests (tabular) | City of Cape Town open data | Water fault reports by ward and date | Profiled; licence attribution to confirm |
| Ward boundaries | Municipal Demarcation Board | Map reports to wards | Ward vintage to decide |
| Ward population | Stats SA Census 2022 or WorldPop | Per-1,000 rates | Decision pending (P3-03) |

### 4. Method

1. Pull service requests and keep water fault codes in three groups: supply failure, network leak and water quality.
2. Remove duplicate notifications and normalise ward codes. Count unknown wards; never drop them.
3. Calculate reports per 1,000 residents, per ward, per month, per group.
4. Compare the last 12 settled months with the 12 before to show the trend.
5. Calculate the share of reports closed within 1, 3 and 7 days (experimental).
6. A water-services expert reviews the code grouping and the settled-month rule.

### 5. Expected outputs

- Public ward-level view of water fault reports, trends and closure times
- Public methods page with a source-bias section (P3-05)
- Open, documented dataset and pipeline code
- Short findings note for partners and funders

### 6. User groups

| User | What they need |
|---|---|
| Residents | Know how their ward compares and whether it is improving |
| Journalists | Reliable, sourced figures they can quote |
| Ward committees | Evidence to raise service issues with the City |
| Researchers | Clean, documented data and a reusable method |

### 7. Risks

| Risk | Mitigation |
|---|---|
| Reports are read as outages | State "reports measure what people reported" with every view |
| Some areas under-report (cost, trust, access) | Publish the source-bias section; never rank communities |
| Points could identify a single home | Publish ward and grid aggregates only; suppress cells under 5 reports |
| Completion-rate drop read as poor performance | Mark closure measure as experimental until the City explains the drop |
| City changes the data layer | Pin by item ID, check schema on every run, alert on change |

The full risk register follows in P3-06.

### 8. Success measures

| Measure | Target |
|---|---|
| Data, method, value, safety and sustainability gates | All five signed off before release |
| Method review | Completed by a named water-services expert |
| Public release | Ward view and methods page live |
| Use | At least one partner, ward committee or journalist uses the output |
| Upkeep | Pipeline runs monthly within about 4 hours of maintenance a month |

### 9. Open decisions

- Ward boundary vintage (2021 or 2026 delimitation)
- Ward population source (P3-03)
- Length of the settled-after window
- Whether meter leaks become a fourth group
- Who reviews the method for water services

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

**Final location of this brief:** _link to shared folder_

---

## Related

- [P3-01 Pilot selection decision](p3-01-pilot-selection-decision.md)
- [Project board](../project-board.md): Phase 3, Pilot Design
- [Infrastructure question spec](../../domains/infrastructure/question.yaml)
- [Infrastructure blueprint](../../domains/infrastructure/BLUEPRINT.md)
