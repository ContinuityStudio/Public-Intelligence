# Write Public Methods Page with Source-Bias Section

| | |
|---|---|
| **Task ID** | P3-05 (blueprint card INF-11 ⭐) |
| **Phase** | 3 · Pilot Design |
| **Labels** | `comms`, `tech`, `docs` |
| **Blocked by** | — |
| **Size** | Small |
| **File created** | `domains/infrastructure/methods.md` |
| **Status** | Page written in `domains/infrastructure/methods.md`; reviews open |
| **Owner** | _To be assigned_ |

---

## Purpose

Write the public page that explains how the Cape Town water figures are made. It must include a dedicated section on source bias, and follow the structure in the [infrastructure blueprint](../../domains/infrastructure/BLUEPRINT.md).

**Done when** (from the blueprint):

- A reader with no data background understands **why a low rate does not mean good service**.
- The page is written in plain language.
- Every number links to the [research report](../products/05-infrastructure/research.md).

---

## Checklist

- [ ] Draft the methods page outline per the infrastructure blueprint
- [ ] Write the detailed methods description
- [ ] Add a section explicitly addressing source bias
- [ ] Review with the technical and communications leads
- [ ] Publish the page in the agreed documentation location

---

## 1. Required outline

The blueprint (INF-11) requires these sections:

| # | Section | What it covers |
|---|---|---|
| 1 | What this page shows | The question, in plain words |
| 2 | Where the data comes from | The City's service-request data |
| 3 | What we count | The four measure groups |
| 4 | Where we place each report | The ward unit |
| 5 | How we make fair comparisons | The per-1,000 denominator and reporting intensity |
| 6 | Why recent months may change | Settled and provisional months |
| 7 | How we protect privacy | Aggregation and suppression |
| 8 | Source bias | One `## Source bias` section per source |
| 9 | What we do not claim | Limits and claims not allowed |
| 10 | Corrections and contact | How to report an error |

---

## 2. Draft page

> Copy the text below into `domains/infrastructure/methods.md` once reviewed. Items in _italics with brackets_ wait on open decisions. Number links point to the reference list in the research report.

---

### How we measure water reliability in Cape Town

#### What this page shows

For each ward in Cape Town, we show how often residents report water problems, whether that is changing, and how quickly the City closes the reports.

These figures count **reports**, not faults. A report is a request someone made to the City. A ward with few reports does not always have good water. Read the "Source bias" section before drawing conclusions.

#### Where the data comes from

We use the City of Cape Town's open service-request data. It lists every request residents made through the City's C3 system since January 2023, and the City updates it continuously. In December 2026 it held more than 4.6 million requests ([research, ref 1–2](../products/05-infrastructure/research.md)).

#### What we count

We keep four groups of water problems apart. We never add them into one score.

| Group | What it means | Examples |
|---|---|---|
| Supply failure | No water, or low pressure | No supply, low pressure |
| Network leak | Water escaping from City pipes | Burst pipes, leaks in the road |
| Water quality | Water that looks or tastes wrong | Discoloured water, bad taste |
| Informal-settlement water | Faults at communal standpipes and taps | Standpipe leaks, broken taps |

We leave out meter faults, theft, missing covers and admin requests. They are not water failures as residents experience them.

#### Where we place each report

Each report is placed in a ward using its location. Cape Town has 118 wards under the 2026 boundaries. If a report has no location, we use the ward the City recorded, and we label it. Reports with no usable ward are counted as "unknown". We never drop them.

#### How we make fair comparisons

Bigger wards produce more reports. So we show **reports per 1,000 residents**. _[Population source to be confirmed: WorldPop or Stats SA estimates.]_

Some wards report more of everything. So next to every water figure we show a **reporting-intensity** figure: all non-infrastructure requests (such as refuse, street lights and billing) per 1,000 residents. This is a rough guide, not a measure of service. It helps you tell a ward that reports a lot in general from a ward that reports a lot of water problems.

We show wards against an expected range. We never rank them in a list.

#### Why recent months may change

The City fills in locations and completion dates some weeks after a report is made. So we treat the last three months as **provisional**. Figures for those months may change.

#### How we protect privacy

A report's location can point to a single home. So we never publish individual reports or points. We show totals by ward and by small grid areas only. We hide any total of fewer than 5 reports. We never name City staff or work centres.

---

### Source bias

#### Source bias: City service requests

**Who reports, and who does not.** People report problems when they know how, can afford to, and trust that the City will act. Not everyone can.

- A study for the City found that formal areas logged about **six times** more water and sanitation complaints than informal settlements, even though informal settlements are hit hardest ([research, ref 27](../products/05-infrastructure/research.md)).
- Studies of complaint data in New York found that lower-income areas report less, despite greater need ([research, refs 28–29](../products/05-infrastructure/research.md)).

**What this means for you:** a ward with a low rate may have good water. It may also have many problems that nobody reported. We cannot tell these apart from report data alone. That is why we show the reporting-intensity figure, and why we never call a ward "reliable".

**Other gaps in this source:**

- Dates are recorded as days only, with no time of day.
- About 6% of rows repeat the same request. We remove the repeats.
- The City records wards under both 2021 and 2026 boundaries. We use the report location where we can.
- Recorded completion dates fell from about 97% of reports in 2023 to about 80% in 2025/26. The cause is unknown. Our "time to close" figure is **experimental** for this reason.

#### Source bias: population figures

_[Complete once the population source is chosen.]_ Population figures are estimates. Modelled estimates such as WorldPop are often least accurate in informal settlements and fast-growing areas, which can push rates up or down in those wards.

#### Source bias: ward boundaries

Ward boundaries changed in 2026. Older reports may carry a 2021 ward. Where a report has no location, its ward may not match today's boundaries.

---

### What we do not claim

- We do not say a ward had more outages. Reports are not outages.
- We do not say why problems happen (for example old pipes, neglect or politics) unless a human reviewer has written or approved it.
- We do not rank or score communities.
- We do not treat the fall in recorded completion dates as a fall in City performance until the City explains it.

#### Corrections and contact

If you find an error, _[contact route to be agreed]_. We log every correction publicly.

---

## 3. Review

| Reviewer | Role | Date | Feedback | Resolved |
|---|---|---|---|---|
| | Technical lead | | | ☐ |
| | Communications lead | | | ☐ |
| | Water-services reviewer (if named) | | | ☐ |

**Plain-language check:** ask one person with no data background to read the page and explain why a low rate does not mean good service. Record the result here.

**Published at:** _

---

## Related

- [Infrastructure blueprint](../../domains/infrastructure/BLUEPRINT.md): INF-11
- [Infrastructure question spec](../../domains/infrastructure/question.yaml)
- [05-infrastructure research](../products/05-infrastructure/research.md)
- [P3-04 Spec update (INF-01)](p3-04-inf-01-spec-update.md): adds the informal-settlement group and reporting-intensity measure this page describes
- [P3-06 Pilot risk register](p3-06-pilot-risk-register.md): risks R1, R2, M1–M3
