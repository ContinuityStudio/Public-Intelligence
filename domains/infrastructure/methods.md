# How we measure water reliability in Cape Town

> **Status: draft.** No figures are published yet. A water-services expert still has to review this method.

## What this page shows

For each ward in Cape Town, we count how often people report water problems, whether that is changing, and how quickly the City records the reports as closed.

We count **reports**, not faults. A report is a request that someone made to the City. **A ward with few reports does not always have good water.** People there may have problems that they did not report. The source bias sections below explain why.

## Where the data comes from

We use the City of Cape Town's open service-request data. It holds requests made to the City since January 2023. In December 2026 it held about 4.6 million rows ([profile](../../docs/research/cct-service-requests-profile.md); [research, refs 1 and 2](../../docs/products/05-infrastructure/research.md#12-sources)).

## What we count

We keep four groups of water problems apart. We never add them into one score.

| Group | What it means | Examples |
|---|---|---|
| Supply failure | No water, or low pressure | No supply, low pressure |
| Network leak | Water escaping from City pipes | Burst pipes, leaks in the road |
| Water quality | Water that looks or tastes wrong | Discoloured water, bad taste |
| Informal-settlement water | Faults at shared taps and standpipes | Standpipe leaks, broken or stolen taps |

We leave out water meter faults, stolen meters, missing covers and office requests. Stolen shared taps do count, because people lose the place where they get water.

The full list of complaint codes is in the [question file](question.yaml).

## Where we place each report

We use the location of the report to find its ward. We use the 118 wards of 2026 ([profile](../../docs/research/cct-service-requests-profile.md#ward-boundaries-changed-in-2026)).

If a report has no location, or its location is outside every ward, we count it as **unknown**. We do not guess a ward, and we do not drop the report.

## How we make fair comparisons

Wards with more people produce more reports. So we plan to show **reports per 1,000 residents**. This needs a population figure for each ward, which is not in place yet.

Some wards report more of everything. So we also count the other requests from each ward, such as refuse, street lights and billing. We call this **reporting intensity**. It is a rough guide, not a measure of service. It helps you see whether a ward reports a lot in general, or mostly about water.

We do not rank wards.

## Why recent months may change

The City adds locations and completion dates weeks or months after a report is made. In October 2026, only 14% of that month's water requests had a location ([profile](../../docs/research/cct-service-requests-profile.md#the-data-settles-over-time)). So we label the latest three months **provisional**. Their figures can change.

## How long the City takes to close reports

We measure the share of reports closed within 1, 3 and 7 days. The data has dates but no time of day, so we count whole days.

This measure is **experimental**. Completion dates were recorded for 97% to 100% of water requests in the 2023 and 2024 months we checked, but for 72% to 80% in the settled 2025 and 2026 months ([profile](../../docs/research/cct-service-requests-profile.md#the-data-settles-over-time)). We do not know why. For any month where fewer than 90% of reports have a completion date, we show no shares.

## How we protect privacy

A report's location can point to one home. So we will never publish single reports or points. We will publish totals only, and hide any total below 5 reports. We never name City staff or work centres.

## Source bias: cct_service_requests

This source is the City's service-request data.

**It shows who reports, not where all the faults are.** People report when they know how, can afford to, and trust that the City will act. Not everyone can.

- A study for the City found that formal areas logged about **six times** more water and sanitation complaints than informal settlements, even though informal settlements are hit hardest ([research, ref 27](../../docs/products/05-infrastructure/research.md#12-sources)).
- Studies in New York and Kansas City found that lower-income areas under-report ([research, refs 28 and 29](../../docs/products/05-infrastructure/research.md#12-sources)).

**Imagine** two wards with the same burst pipe. In ward A, 20 people phone the City. In ward B, nobody phones, because earlier calls were not answered. Ward A shows 20 reports and ward B shows none. The water is equally bad in both. This is why a low rate does not mean good service.

**Other limits:**

- About 6% of rows in the month we profiled repeat the same request. We count each request once.
- Several people can report one burst pipe. We keep those reports, and we publish the share that look like repeats.
- Reports with no location are counted as unknown. If some areas have more of these, their ward figures are too low.

## Source bias: cct_wards_2026

This source is the City's map of ward boundaries.

- It holds the 2026 boundaries only. We place older reports in the 2026 wards too, so a ward means the same area in every month. That area may differ from the ward people knew before 2026.
- The ward that the City wrote on a report can differ from ours. In a sample from 1 September 2026, this happened for 32% of requests with a location ([profile](../../docs/research/cct-service-requests-profile.md#ward-boundaries-changed-in-2026)).
- A ward is large. One figure for a ward can hide big differences between the streets and settlements inside it.

## What we do not claim

- We do not say that a ward had more outages. Reports are not outages.
- We do not say that a ward with few reports has reliable water.
- We do not say why problems happen, unless a human reviewer wrote or approved it.
- We do not score or rank communities.
- We do not read the fall in recorded completion dates as worse work by the City.

## Corrections

If you find an error, [open an issue](https://github.com/ContinuityStudio/Public-Intelligence/issues/new/choose). Do not include personal details, because issues are public.
