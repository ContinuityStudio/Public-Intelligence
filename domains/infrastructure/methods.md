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

**Sanitation.** We also count reports about blocked, overflowing or broken sewers, and about shared toilets in informal settlements. They stay in a table of their own and are never added to the water reports. We leave out routine work such as emptying tanks, and plumbing inside council homes. The pages do not show these counts yet, and an expert still has to review the list of codes.

## Where we place each report

We use the location of the report to find its ward. We use the 118 wards of 2026 ([profile](../../docs/research/cct-service-requests-profile.md#ward-boundaries-changed-in-2026)).

If a report has no location, or its location is outside every ward, we count it as **unknown**. We do not guess a ward, and we do not drop the report.

## How we make fair comparisons

Wards with more people produce more reports. So we show **reports per 1,000 residents**. If 12 reports come from a ward with 48,000 residents, the rate is 0.25 per 1,000. A report with no known ward has no rate.

The number of residents in each ward is an estimate. We take a map of estimated population for 2026 from WorldPop, add it up for each ward, and scale it so that all wards together match the city total from Stats SA, about 5.03 million people ([question file](question.yaml)). We use the same population for every month.

Some wards report more of everything. So we also count the other requests from each ward, such as refuse, street lights and billing. We call this **reporting intensity**. It is a rough guide, not a measure of service. It helps you see whether a ward reports a lot in general, or mostly about water.

We do not rank wards.

## Where in a ward the reports come from

A ward is large, so we also count reports in small areas. Each one is a six-sided cell of about 0.7 square kilometres. All cells have about the same size, and they do not follow ward boundaries. A cell that crosses a ward boundary is labelled, because some of its reports come from the next ward.

We count per half-year, not per month, because most cells have few reports in one month. We use only months in which at least 85% of the city's water reports have a location. We show that share, and how many months are included. A half-year appears only when all six of its months are settled.

A cell with no reports has no row. That does not mean that the water there is good.

## Why recent months may change

The City adds locations and completion dates weeks or months after a report is made. In October 2026, only 14% of that month's water requests had a location ([profile](../../docs/research/cct-service-requests-profile.md#the-data-settles-over-time)). So we label the latest three months **provisional**. Their figures can change.

## How we decide that something changed

We compare the last 12 settled months with the 12 months before. Counts go up and down by chance, so for each period we work out a range that the count could reasonably fall in (a 90% interval). We say "up" or "down" only when the two ranges do not overlap and there are at least 30 reports in each period. Otherwise we say that there is no clear change, or that there are too few reports.

The share of reports with a location also changes over time. When fewer reports have a location, every ward seems to report less. So we repeat the comparison with that share taken into account, and we mark a change only when both comparisons agree.

## How we decide that a month is unusual

For each ward and each group, we work out how many reports would be normal in that month. We use three things:

1. **The usual level of the ward.** We look at the other settled months, up to 24 months before and after. We leave out months that were far from normal.
2. **The season.** Some months always have more reports than others. We measure this for the whole city, because one ward has too few reports to show it.
3. **The share of reports with a location.** When fewer reports in the city have a location, we expect fewer in every ward.

The month that we test is not part of its own usual level or season.

The result is an expected number with a low end and a high end. A normal month falls between them about 99 times out of 100. There are many wards and months, so a few normal months will still fall outside. We say that a month had **more or fewer reports than expected**. We do not say that there was an outage, and we do not say why.

The home page lists a ward only when its latest two settled months were both above, or both below, the range. One month is not enough, because chance alone puts a few wards outside the range every month. The list is in ward order and shows falls as well as rises.

We show no range when a ward has fewer than 5 reports in a normal month, or when there are fewer than 24 other settled months to learn from. We never mark a provisional month, because its number will still change. We also never mark a month whose count is hidden.

We work out the range only from counts that are already public. For a hidden count we use 2.5, whatever the real number is. So nobody can use a range to find a hidden count.

This method still has to be reviewed by an expert.

## What could go with an unusual change

When a ward stands out, we run the same fixed checks each time. Each one compares the change with something else that could have moved in the same months:

- Did people in the ward report more, or less, of everything?
- Did the same thing happen in the rest of the city?
- Is the change in one small part of the ward?
- Did many people report the same fault?
- Did the City record locations differently?

For each check, we work out how much of the change goes along with it. If it is at least half, we say that it **fits the data**. If it is at most a fifth, we say that it **does not fit the data**. In between, or when there is too little data, we say that we **cannot tell**. If we hold no record at all, we say so, and we name the record that is needed. For example, we have no record of pipe work yet.

These checks do not find causes. Two things that move together can still have nothing to do with each other. More than one check can fit, and the real reason may be something that we do not test. Code applies the rules, not AI. We will not show these checks until an expert has approved the rules and the wording.

## How long the City takes to close reports

We measure the share of reports closed within 1, 3 and 7 days. The data has dates but no time of day, so we count whole days.

This measure is **experimental**. Completion dates were recorded for 97% to 100% of water requests in the 2023 and 2024 months we checked, but for 72% to 80% in the settled 2025 and 2026 months ([profile](../../docs/research/cct-service-requests-profile.md#the-data-settles-over-time)). We do not know why. For any month where fewer than 90% of reports have a completion date, we show no shares.

## How we protect privacy

A report's location can point to one home. So we will never publish single reports or points. We will publish totals only, and hide any count from 1 to 4. Sometimes we hide one more count, so that nobody can work out a hidden one from a total. For small areas we also check this against the ward totals. We never name City staff or work centres.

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

## Source bias: worldpop_zaf_100m_2026

This source is a map of estimated population from the University of Southampton.

- It is a model, not a count. It spreads census totals over the land with the help of satellite images of buildings.
- It is least certain in informal settlements and in areas that grow fast. If it counts too few people in a ward, the rate for that ward is too high. If it counts too many, the rate is too low.
- The version we use is an early release, and its makers may still correct it.

## Source bias: statssa_midyear_2025

This source is the official population estimate from Statistics South Africa. We use one number from it: the total for Cape Town.

- The total is for the middle of 2025. We work it out from the Western Cape total and Cape Town's rounded share of it.
- It is higher than the 2022 census count of about 4.77 million. People disagree about how many residents that census missed. A different total would move every ward's rate up or down by the same proportion, so it would not change how wards compare.

## What we do not claim

- We do not say that a ward had more outages. Reports are not outages.
- We do not say that a ward with few reports has reliable water.
- We do not say why problems happen, unless a human reviewer wrote or approved it.
- We do not score or rank communities.
- We do not read the fall in recorded completion dates as worse work by the City.

## Corrections

If you find an error, [open an issue](https://github.com/ContinuityStudio/Public-Intelligence/issues/new/choose). Do not include personal details, because issues are public.
