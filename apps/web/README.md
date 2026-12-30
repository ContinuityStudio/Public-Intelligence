# Website

A static site built with [Astro](https://astro.build). Every page is written to HTML at build time. There is no web server code here and no UI framework in the browser. Small scripts add to pages that already work without them.

## Run it

You need Node 22.23.4 or newer (CI uses 24) and Google Chrome for the tests.

```sh
cd apps/web
npm ci
PI_WEB_DATA=sample npm run dev      # local site with reload
npm run check    # types
PI_WEB_DATA=sample npm run build    # writes dist/
npm test         # checks dist/ in a real browser
```

Set `CHROME=/path/to/chrome` if Chrome is not in its usual place.

## Which data a build shows

The pages are made from answers of the read-only API. `uv run pi web-data` runs that API and saves its answers in `apps/web/data/` (not in git). Then `npm run build` reads them.

| Data | How | Shows | Notice on every page |
|---|---|---|---|
| public | `uv run pi web-data` | released findings that passed their gates | none |
| preview | `uv run pi web-data --preview` | drafts too | "Draft for review" |
| sample | `PI_WEB_DATA=sample` | the made-up files in `fixtures/` | "Sample figures" |

`PI_WEB_DATA` can also be the path of a folder that `pi web-data --out` wrote. Only a public build may go live: `uv run pi web-check apps/web/dist` fails on the other two. When an answer does not exist, the page says that nothing is published yet.

## Search and forms

The pages are static, and the API answers under `/api/` on the same address. The web server must pass `/api/*` on to it and remove the prefix. Set `PI_API_URL` for the build if the API is elsewhere, and `PI_SITE_URL` for the API in that case.

The search form is a plain form. `GET /api/find` reads the search and sends the reader to a page: a ward, a suburb with its wards, a choice between places with the same name, or a page that says what we do not have. With JavaScript the field also shows suggestions. The request form posts to `/api/ask` and asks for no name or contact details. The mistake form posts to `/api/report`.

When the API does not answer, the web server should show `/search-down/` for `/api/*` (for example with an error page for 502, 503 and 504). It links to every ward and topic, which do not need the API.

## When there is no answer

| Case | Page |
|---|---|
| A topic without figures | `/ask/<topic>/`, or `/ask/<topic>/ward-<n>/` when one ward was named |
| A place that we do not know | `/outside/` |
| A search that names no topic and no place | `/not-understood/` |
| A source that nobody has checked | `/unverified/<id>/` |
| The search does not work | `/search-down/` |

## The proof of a finding

`Proof.astro` shows one finding with its status, record counts, missing records, versions and rows. Stored findings have a page at `/proof/<id>/`, and monthly figures at `/water/ward-<n>/proof/<kind>/`. A link with `data-proof` opens the same part in a panel. The download is a CSV file at the same address, with source, dates and licence in every row.

## The result page

`src/pages/water/ward-[number]/[...view].astro` builds four pages for each ward: `/water/ward-87/` for residents, and the same address with `journalist/`, `councillor/` or `researcher/`. `src/lib/views.ts` holds the order of the blocks. A view may change the order, one line of guidance and which details start open. A test compares the claims, values, limitations and sources of the four pages.

The headline comes from `src/lib/headline.ts`. It names a kind of report only when `GET /signals` lists it for the ward, and it always shows a status. `?kind=network_leak` shows one kind of report. It hides the parts of the page that carry `data-kind` for another kind. Caveats and sources never carry it.

The trend chart (`TrendChart.astro`, with its geometry in `src/lib/trend.ts`) and the ward comparison (`Against.astro`) are SVG, drawn at build time. A part with `data-kinds="network_leak"` appears only when that kind is chosen. The page prints on one A4 page, and a test checks this for every reading view.

## The explore page

`src/pages/explore/index.astro` draws every ward for the latest settled month. `src/scripts/explore-map.ts` changes the kind of report, the month and the ward, and keeps them in the address: `/explore/?kind=network_leak&month=2026-06&ward=87`. The figures come from `GET /ward-months` and are saved as one JSON file for each kind, loaded when a reader chooses it. `src/lib/shade.ts` decides the strength of a colour. It is the same in every month.

## Comparing wards

`/compare/?wards=12,87&kind=network_leak` shows up to six chosen wards. They stay in number order, so the page is never a ranking. Without JavaScript it shows every ward. A search that names two wards or more leads here.

## Lines to quote and print

`Quote.astro` gives the headline and each finding as a line with its period, status, source and address. Every reading view has it, and it starts open for journalists. On paper the colours in `tokens.css` become grey, and the last line has the page address and the date.

## Methods, sources, corrections and coverage

`src/lib/methods.ts` makes `/methods/<topic pack>/` from `domains/<topic pack>/methods.md`. Edit that file, never the page. A new topic pack with a `methods.md` gets its own page. `/sources/<id>/` comes from the source registry (`GET /sources`), and its limits come from the "Source bias" section of the method. `/corrections/` lists `GET /corrections`, and `/coverage/` lists `GET /coverage`.

## The ward map

`src/components/WardMap.astro` draws the wards as SVG at build time, without a map library and without tiles. Colour is only for wards outside their own expected range. A small ward can have twice its usual reports by chance, so the ratio alone gives no colour. Hidden counts, missing baselines and provisional months have a pattern. The tints pass the colour-blindness check at the values in `tokens.css`.

## Rules that the tests enforce

- The first load of every page is under 500 KB, and nothing is loaded from another site.
- Every page has its core content with JavaScript off. A control that needs a script has the attribute `data-needs-script` and stays hidden without it.
- No accessibility errors (axe) at 360, 768 and 1440 px, and no sideways scrolling.
- Every control can be reached with the Tab key and has a visible focus outline.
- All text is in `src/strings/en.ts`. Text about the data comes from the API.
- Colours are defined only in `src/styles/tokens.css`.
- Every link inside the site leads to a page that exists. Add pages to `src/lib/site.ts` when they are built.

`/components/` shows the shared parts in one place. Square corners, thin lines, no shadows or gradients. A dashed line always means missing or unverified.
