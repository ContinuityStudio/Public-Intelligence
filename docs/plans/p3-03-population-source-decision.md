# Decide Population Source for Per-1,000 Rates

| | |
|---|---|
| **Task ID** | P3-03 |
| **Phase** | 3 · Pilot Design |
| **Labels** | `tech` |
| **Blocked by** | — |
| **Unblocks** | PLT-02 (Population per ward and H3 cell), then INF-05 (Rates per 1,000 residents) |
| **File touched** | [domains/infrastructure/question.yaml](../../domains/infrastructure/question.yaml) |
| **Status** | Open, decision pending |
| **Decision maker** | Maintainer |

---

## Purpose

Choose the population source for per-1,000 rate calculations: WorldPop or Stats SA estimates. Record the decision and its rationale in `domains/infrastructure/question.yaml`, so it can be traced later.

**Done when:** the decision is recorded in `question.yaml`, and the team has been told. This unblocks PLT-02. The platform blueprint says not to start PLT-02 until the decision is recorded.

---

## Checklist

- [ ] Review WorldPop and Stats SA population estimates
- [ ] Assess suitability for the pilot context
- [ ] Document the decision and rationale in `question.yaml`
- [ ] Notify relevant team members of the decision

---

## 1. The options

| | **A. Stats SA ward estimates** | **B. WorldPop 100 m grid** |
|---|---|---|
| **Product** | Ward-level Small Area Population Estimates (SAPE) 2022 | WorldPop South Africa 100 m population, 2025/26 |
| **Publisher** | Statistics South Africa | University of Southampton |
| **How it is built** | Census 2022 and 2011 combined by raking; small cells suppressed | Modelled from census totals, satellite imagery and building footprints |
| **Boundaries** | 2021 wards (116) | Grid; can be summed into any area |
| **Fits 2026 wards (118)?** | No. Needs a 2021 → 2026 crosswalk | Yes. Sum cells inside each 2026 ward |
| **Fits H3 res 8 cells?** | No | Yes |
| **Licence** | Stats SA terms (not yet checked) | CC BY 4.0 |
| **Access** | Unverified. The PDF returned 403 on 8 Dec 2026; no confirmed data download | Open GeoTIFF download |
| **Official standing** | Official national statistics | Academic model; not official |
| **Known weakness** | Tied to old boundaries; suppression in small cells | Least accurate in informal settlements and fast-growing areas |

Sources: [05-infrastructure research](../research/products/05-infrastructure.md) §5–6, refs 46–47; [ZA data sources](../research/za-data-sources.md).

---

## 2. Suitability for the pilot

| Criterion | A. Stats SA | B. WorldPop | Why it matters |
|---|---|---|---|
| Matches the primary unit (2026 wards) | ✗ | ✓ | Reports are placed in 2026 wards from their coordinates |
| Supports the H3 secondary view | ✗ | ✓ | Blueprint shows H3 res 8 in well-covered months |
| Open licence for republishing | ? | ✓ | Every figure is public |
| Download available now | ? | ✓ | PLT-02 cannot start without data |
| Official credibility | ✓ | ✗ | Journalists and the City will ask whose numbers these are |
| Accuracy in informal settlements | ~ | ✗ | These wards are most at risk of looking "reliable" |
| Reusable by later products | ~ | ✓ | Products 07, 08, 10 and 12 also need population |

**Neither option is good enough alone.** WorldPop fits the pilot's units and licence. Stats SA gives the figures official standing.

---

## 3. Recommendation

**Use WorldPop, calibrated to the Stats SA City of Cape Town total. Keep Stats SA ward estimates as a check.**

This matches the research recommendation and the method already written in the platform blueprint (PLT-02).

**How it works:**

1. Sum WorldPop 100 m cells into each 2026 ward and each H3 res 8 cell.
2. Scale all values so the city total matches the Stats SA total for Cape Town.
3. Where Stats SA ward estimates can be obtained, compare them with the WorldPop ward totals on 2021 boundaries. Publish the comparison and flag wards that differ by more than an agreed margin _(margin to agree; for example 20%)_.
4. Record the method and source IDs on every population row (`geo_population.method`, `source_ids`).

**Rationale:**

- It is the only option that works for 2026 wards and H3 cells without a crosswalk.
- It is openly licensed (CC BY 4.0), so the rates can be republished.
- Calibration to Stats SA keeps the city total consistent with official figures.
- The ward-level check makes errors visible rather than hidden.
- The weakness in informal settlements is disclosed on the methods page (P3-05), not ignored.

**Reasons to choose otherwise:** if partners or funders require official figures only, choose Stats SA and accept that P3-03 then also depends on a 2021 → 2026 ward crosswalk (PLT-01) and on confirming Stats SA licence terms.

---

## 4. Draft entry for `question.yaml`

Replace the `denominator` line under `reports_per_1000`:

```yaml
    denominator: ward population — see population_source
```

Add a new top-level block:

```yaml
population_source:
  decision: worldpop_calibrated_to_statssa
  decided_on: <YYYY-MM-DD>
  decided_by: <maintainer name>
  primary:
    id: worldpop_zaf_100m
    product: WorldPop South Africa 100 m, <year>
    url: https://hub.worldpop.org/doi/10.5258/SOTON/WP00246
    licence: CC BY 4.0
  calibration:
    target: Stats SA City of Cape Town total, <year and product>
  check:
    id: statssa_sape_2022_wards
    product: Stats SA ward-level Small Area Population Estimates 2022 (2021 wards)
    use: compare with WorldPop on 2021 boundaries; flag wards differing by more than <margin>
  rationale: >
    Only option that fits 2026 wards and H3 cells without a crosswalk, and is
    openly licensed for republication. Calibration keeps the city total
    consistent with official statistics. Known weakness: modelled estimates
    are least accurate in informal settlements; disclosed on the methods page.
  evidence: docs/research/products/05-infrastructure.md §5–6, refs 46–47
```

Then:

- Remove "Ward population source" from `open_decisions`.
- Update `gates.data.evidence` to drop "Blocker: ward population denominator not yet chosen."
- Bump `version` and `updated`.

---

## 5. Decision record

**Decision:** _

**Date:** _

**Decided by:** _

**Notes or changes to the recommendation:** _

---

## 6. Notify

| Who | Why | Notified |
|---|---|---|
| PLT-02 owner | Can now start building population per ward and H3 cell | ☐ |
| INF-05 owner | Rates per 1,000 depend on PLT-02 | ☐ |
| P3-05 owner (methods page) | Fill in the "Source bias: population figures" section | ☐ |
| Partners | Decision affects every published rate | ☐ |

---

## Related

- [Platform blueprint](../../pi_platform/BLUEPRINT.md): PLT-02
- [Infrastructure blueprint](../../domains/infrastructure/BLUEPRINT.md): INF-05
- [05-infrastructure research](../research/products/05-infrastructure.md)
- [P3-05 Methods page](p3-05-inf-11-methods-page.md)
- [P3-06 Pilot risk register](p3-06-pilot-risk-register.md): risk D1
