/**
 * All English text on the website. A translation is a second file with the same keys.
 * Text that comes from the data (labels, caveats, reasons) is not here: the API sends it.
 */
export const en = {
  lang: 'en-ZA',
  siteName: 'Public Intelligence',
  siteLine: 'Public records on Cape Town, joined up so anyone can check them.',
  skip: 'Skip to the main content',

  notice: {
    sample: 'Sample figures. They are made up and are not findings about any ward.',
    preview: 'Draft for review. These figures have not been checked by a reviewer. Do not quote them.',
  },

  nav: { explore: 'Explore', label: 'Main', language: 'English', languageLabel: 'Language:' },
  footer: { label: 'About this site', source: 'Source code' },

  search: {
    label: 'Search by suburb, ward or question',
    placeholder: 'Suburb, ward or question',
    submit: 'Search',
    places: 'Places',
    topics: 'Topics',
    inWards: (wards: string) => `in ${wards}`,
    andMore: (n: number) => `and ${n} more`,
    notCovered: 'not covered yet',
    found: (n: number) => (n === 1 ? '1 suggestion' : `${n} suggestions`),
    nothing: 'No suggestions. You can still search.',
    try: 'Try',
    examples: ['Khayelitsha', 'Ward 87', 'burst pipes'],
  },

  filter: { remove: 'Remove filter:' },

  care: {
    title: 'Read with care',
    notes: [
      'Reports show what people reported, not every fault.',
      'A low number can mean people report less, not that service is good.',
      'The last three months are provisional and will change.',
      'The City records dates only, not times of day.',
    ],
  },

  chart: { method: 'Method', download: 'Download', table: 'Show as a table' },

  /** Ways to say a number. A hidden or missing number uses the reason that the data gives. */
  value: {
    times: (ratio: string) => `${ratio}x expected`,
    within: 'within the expected range',
    above: 'above the expected range',
    below: 'below the expected range',
    provisional: 'provisional',
    hidden: 'Hidden',
    missing: 'No figure',
  },

  map: {
    legend: 'Reports against expected level',
    fewer: 'Fewer',
    expected: 'Expected range',
    more: 'More',
    half: '0.5x',
    half_more: '1.5x',
    hidden: 'Hidden: a small count',
    missing: 'No fair baseline',
    provisional: 'Provisional, not judged yet',
    choose: 'Choose a ward',
    none: 'None',
    hint: 'Select a ward to see its figure.',
    open: 'Open the answer',
    notPublished: 'There are no published figures for this map yet. The wards are shown without values.',
    caption: (what: string, when: string) => `${what}, ${when}, by ward`,
    scale: '20 km',
    zero: '0',
    ward: 'Ward',
    reports: 'Reports',
    expectedNumber: 'Expected',
    ratio: 'Times expected',
    reading: 'Reading',
    boundaries: (publisher: string) => `Ward boundaries: ${publisher}`,
    sea: { atlantic: 'Atlantic', ocean: 'Ocean', bay: 'False Bay' },
    places: {
      atlantis: 'Atlantis',
      city: 'City centre',
      bellville: 'Bellville',
      simonsTown: 'Simon’s Town',
      somersetWest: 'Somerset West',
      durbanville: 'Durbanville',
      mitchellsPlain: 'Mitchells Plain',
    },
  },

  explore: {
    title: 'Explore wards',
    topic: 'Water reports',
    kind: 'Kind of report',
    noKind: 'no figures',
    table: 'Show as a table',
    whole: 'Show the whole city',
    near: 'Show the suburbs larger',
    ward: 'Ward',
    pick: 'Choose a ward to see its figure.',
    month: 'Month',
    play: 'Play',
    pause: 'Pause',
    next: 'Next month',
    drag: 'Drag to change',
    provisional: 'Provisional, not judged yet',
    expected: 'the number of reports expected here',
    trend: 'Reports against the expected level, over all these months',
    open: 'Open the answer',
    bars: 'The bars show the reports of all wards together. Hidden counts are not in them.',
    fixed: 'Colours mean the same in every month.',
    noScript: 'This page shows the latest settled month. With JavaScript you can choose other months and kinds of report.',
    description: 'Reports about water in every ward of Cape Town, for 36 months, against the expected level.',
    caption: (what: string, when: string) => `${what}, ${when}, by ward`,
  },

  ward: {
    title: (name: string) => `Water in ${name}`,
    lead: 'Reports about water faults, month by month.',
    month: 'Month',
    notPublished: 'We have not published figures for this ward yet.',
    why: 'Figures appear here after the method and the sources have been reviewed.',
  },

  /** The reading views. They change order, guidance and open details, never a figure or a caveat. */
  views: {
    label: 'Reading as',
    resident: { label: 'Resident', guide: 'Starts with what was reported near you. All views show the same figures.' },
    journalist: { label: 'Journalist', guide: 'Starts with findings and sources that you can check and quote. All views show the same figures.' },
    councillor: { label: 'Councillor', guide: 'Starts with how this ward compares with other wards. All views show the same figures.' },
    researcher: { label: 'Researcher', guide: 'Starts with sources, definitions and data. All views show the same figures.' },
  },

  confidence: { low: 'Low', medium: 'Medium', high: 'High' },

  result: {
    water: 'Water',
    add: 'Add a filter',
    only: (label: string) => `Only: ${label}`,
    how: 'How we know',
    /** "No water or low pressure" reads badly inside a sentence, so each kind has its own words. */
    reports: (group: string, label: string) =>
      (
        ({
          supply_failure: 'No-water reports',
          network_leak: 'Leak reports',
          water_quality: 'Water quality reports',
          informal_settlement_water: 'Shared tap reports',
        }) as Record<string, string>
      )[group] ?? `Reports of ${label.toLowerCase()}`,
    finding: (what: string, place: string, ratio: string, when: string) =>
      `${what} in ${place} were ${ratio} times the expected level in ${when}.`,
    findingInWords: (what: string, place: string, words: string) => `${what} in ${place}: ${words.charAt(0).toLowerCase()}${words.slice(1)}.`,
    quiet: (place: string) => `Nothing stands out in the water reports of ${place}.`,
    quietNote: 'No kind of report meets our rule for standing out.',
    total: (n: string, months: number, more: boolean) =>
      `${more ? 'At least ' : ''}${n} reports in the last ${months} settled months`,
    trend: 'Reports against the expected level',
    trendNote: 'Each line is reports divided by the number expected. 1x is as many as expected.',
    trendLabel: (kinds: string, place: string) => `${kinds} in ${place}, month by month, against the expected level. The table has every figure.`,
    band: (kind: string) => `Expected range for this ward: ${kind}`,
    gap: 'A gap in a line is a month without a figure. The table says why.',
    provisional: 'Provisional',
    ratioOf: (kind: string) => `${kind}, times expected`,
    everything: (ward: string, middle: string) =>
      `About everything else, people here made ${ward} reports a month for each 1,000 residents. In the middle ward of the city it was ${middle}. This is a stand-in for how readily people report, not a measure of it.`,
    explain: 'What could explain it?',
    explainNote: 'These checks compare records. They do not find a cause. Things that move together can be unrelated.',
    explainScale: 'The small charts show settled months. In each one, a line is compared with its own average over these months, so only the shapes can be compared.',
    explainNotReviewed: 'No expert has reviewed these checks yet.',
    thisWard: (kind: string) => `${kind}, this ward`,
    explainLabel: (question: string, first: string, second: string | null) =>
      second ? `${question} A small chart of ${first} and ${second}.` : `${question} A small chart of ${first}.`,
    timeline: 'Everything on one timeline',
    timelineNote: 'Things that are close in time are not necessarily related. Each row has its own scale.',
    timelineLabel: (kind: string, most: string) => `${kind} by month. The highest bar is ${most} reports. The table above has every figure.`,
    timelineMost: (most: string) => `up to ${most} a month`,
    timelineNone: 'only zero or hidden counts',
    projects: 'City projects',
    noRecord: 'No record yet',
    news: 'Other sources',
    newsNote: 'Not verified, by the date we found them',
    noNews: 'None found',
    missingRecord: 'A record that we do not have',
    needed: (what: string) => `This record would help to answer it: ${what}.`,
    cluster: 'Where reports cluster',
    clusterNote: (kind: string, place: string, start: string, end: string) =>
      `${kind}, in and around ${place}, ${start} to ${end}. Settled months only. Dashed cells hold fewer than five reports, or are hidden to protect such a count.`,
    clusterNone: 'No small area has a report of this kind.',
    clusterLabel: (kind: string, place: string, words: string) => `Map of ${kind} by small area in and around ${place}. ${words}`,
    clusterWords: (most: string, shown: number, hidden: number, share: string) =>
      `The cell with the most reports has ${most}. ${shown} of ${shown + hidden} cells have a figure, and the others are hidden. ${share}% of these reports in the city have a location.`,
    clusterHidden: (hidden: number, share: string) => `All ${hidden} cells are hidden. ${share}% of these reports in the city have a location.`,
    clusterEmpty: 'A place without a cell had no report with a location.',
    clusterCell: 'A cell is about 0.7 square kilometres. It is never one street or address.',
    km: '1 km',
    area: 'Small area (H3 cell)',
    fromTo: (from: string, to: string) => `${from} to ${to}`,
    kinds: 'Which kinds of report',
    kindsNote: 'Each square is one month. Colour is only for months outside the expected range of that kind.',
    kindsLabel: (place: string, words: string) => `Kinds of report by month in ${place}. ${words}`,
    kindsWords: (kind: string, above: number, below: number, judged: number) =>
      judged === 0
        ? `${kind}: no month can be judged.`
        : `${kind}: ${above} of ${judged} settled months above the expected range, ${below} below.`,
    strong: '2x or more',
    less: 'Below',
    against: 'Against every other ward',
    againstNote: (n: number, when: string) => `Each dot is one of ${n} wards in ${when}, in ward order. The line through a dot is its likely range.`,
    againstLabel: (kind: string, words: string) => `${kind}. ${words}`,
    own: (place: string, ratio: string, low: string, high: string) => `${place}: ${ratio}x expected, likely between ${low}x and ${high}x.`,
    noDots: 'No ward has a fair figure for this kind of report in this month.',
    noLine: (kind: string, reason: string) => `${kind}: ${reason}`,
    noDot: (place: string, reason: string) => `${place} has no dot. ${reason.charAt(0).toUpperCase()}${reason.slice(1)}${reason.endsWith('.') ? '' : '.'}`,
    others: (above: number, below: number, without: number) =>
      `${above} wards are above their own expected range and ${below} are below. ${without} have no fair figure.`,
    findings: 'Findings',
    details: 'Details',
    period: 'Period',
    confidence: 'Confidence',
    from: 'Source',
    fetched: 'Fetched',
    number: 'Finding number',
    conflicts: 'These findings disagree with each other',
    sources: 'Sources and method',
    published: (publisher: string, licence: string) => `${publisher}. Licence: ${licence}`,
    fetchedOn: (when: string) => `Last fetched on ${when}.`,
    definitions: 'How each figure is defined',
    unverified: 'Found, but not checked',
    unverifiedNote: 'Nobody has checked these sources yet. No figure on this page comes from them.',
    notVerified: 'Not verified',
    foundOn: (when: string) => `Found on ${when}`,
  },

  home: {
    title: 'See what is happening in your ward.',
    lead: 'Search Cape Town by suburb, ward or question. Every figure leads back to the record behind it.',
    now: 'Standing out now',
    howChosen: 'How these are chosen',
    showAll: (n: number) => `Show ${n} more`,
    span: (start: string, end: string) => `${start} to ${end}`,
    signal: (measure: string, place: string) => `${measure}, ${place}`,
    chart: (title: string, words: string) => `${title}: ${words}. The grey band is the expected range.`,
    topics: 'What you can look up',
    open: 'Open',
    ask: 'Ask for this',
    ready: (month: string) => `Settled figures up to ${month}`,
    review: 'Being reviewed',
    notCovered: 'Not covered yet',
    asked: (n: number) => (n === 1 ? '1 person asked' : `${n} people asked`),
  },

  /** What each topic holds. The names come from the topic list of the platform. */
  topics: {
    water_and_sanitation: 'Faults, leaks, quality and shared taps, by ward and month',
    service_requests: 'Refuse, roads and other reports to the City',
    municipal_spending: 'Budgets, projects and who was paid',
    electricity: 'Outages and faults that people reported',
  } as Record<string, string>,

  /** How a kind of report is named on its own, in a short space. */
  status: { known: 'Known', estimated: 'Estimated', reported: 'Reported' },

  suburb: {
    title: (name: string) => `Which part of ${name}?`,
    oneTitle: (name: string) => `${name} is in one ward`,
    lead: (name: string) => `Records are kept by ward. ${name} covers more than one.`,
    oneLead: 'Records are kept by ward.',
    small: 'The City’s suburb can be smaller than the area that people call by this name. If your street is somewhere else, choose your ward on the map.',
    all: 'Not sure? Find your ward on the map',
    list: 'Wards',
    map: (name: string) => `Map of the wards of ${name}`,
  },

  choose: {
    title: (name: string) => `Which ${name} do you mean?`,
    lead: 'More than one place has this name.',
    list: 'Places',
    inWards: (wards: string) => `In ${wards}`,
  },

  connections: {
    title: (name: string) => `What connects to ${name}`,
    description: (name: string) => `The records behind the water findings of ${name}, and the reason for each link.`,
    lead: 'Each line joins two records. Pick one to see why they are joined, and what the link does not show.',
    nothing: 'We have no checked links for this ward yet.',
    open: 'See what this connects to',
    back: (name: string) => `Back to the answer for ${name}`,
    columns: { reports: 'What people report', place: 'Place', records: 'Where the records come from' },
    solid: 'Solid line: checked',
    dashed: 'Dashed line: missing or not yet verified',
    panel: 'The chosen link',
    choose: 'Choose a link',
    list: 'Show as a list',
    finding: 'The finding',
    why: 'Why they are joined',
    by: 'Added by',
    origin: { generated: 'Software, from the records', curated: 'A person' },
    source: 'Source',
    noSource: 'Not from a dataset',
    date: 'We fetched it on',
    noDate: 'Date not recorded',
    notShown: 'What it does not show',
    state: 'State',
    wrong: 'This link is wrong',
    missing: 'Records we still need',
    leftOut: (n: number) => `${n} more records did not fit on this page.`,
    path: 'A path worth looking into',
    undated: 'No date',
    noProjects: 'We have no record of City projects in this ward yet',
    order: 'Order in time is not proof of cause.',
  },

  report: {
    what: 'What is wrong?',
    privacy: 'We do not ask who you are. Do not type names, phone numbers or addresses.',
    send: 'Send the report',
    thanks: 'Thank you. A person will read your report.',
    thanksLead: 'Nothing changes until then. We cannot write back, because we did not ask who you are.',
  },

  ask: {
    title: (topic: string) => `${topic} is not covered yet`,
    lead: 'We only show figures that we can trace back to a public record. We do not have them for this topic yet.',
    missing: 'What is missing',
    formTitle: 'Ask for this topic',
    why: 'The topics that most people ask for come first.',
    place: 'Your suburb or ward (you can leave this out)',
    privacy: 'We keep the topic and the place. Do not type your name, phone number or address. We do not ask who you are.',
    submit: 'Ask for this',
    meanwhile: 'What you can look up now',
    thanks: 'Thank you. We have counted your request.',
    thanksLead: 'We cannot write back, because we did not ask who you are. New topics appear on the first page.',
    home: 'Back to the first page',
  },

  outside: {
    title: 'We could not find that place',
    lead: 'We only cover the City of Cape Town. Your place may be outside it, or we may know it by another name.',
    tips: ['Try a smaller area, or your ward number.', 'Check the spelling.', 'Choose your ward on the map.'],
    map: 'Open the map',
  },

  notUnderstood: {
    title: 'We did not understand that search',
    lead: 'We would rather ask than guess.',
    tips: [
      'Name one place at a time: a suburb, or a ward number.',
      'Add what it is about, for example: water in Ward 87.',
      'Use a few plain words.',
    ],
  },

  components: {
    title: 'Components',
    lead: 'The shared parts of every page. This page is for people who work on the site.',
    letters: 'Letters',
    lettersNote: 'Each line must show in Overpass, with no letter replaced by another font.',
    afrikaans: 'Afrikaans: môre, reën, ys, skêr, geëet, hoë, brûe, naïef, vóór, dié',
    isixhosa: 'isiXhosa: amanzi, iKapa, uMasipala, iingxelo, ɓ, ’m, Ntsikélelo',
    tshivenda: 'Tshivenḓa: maḓi, ḽiṱa, ṋamusi, ṅanga, Ṱhohoyanḓou, Ḓivhazwakale, Ḽimpopo, Ṋetshifhefhe',
    colours: 'Colours',
    controls: 'Controls',
    button: 'Button',
    filter: 'Ward 1',
    status: 'Reported',
    unverified: 'Not verified',
    source: 'Name of the source',
  },

  notFound: {
    title: 'We could not find that page',
    lead: 'The address may be old or have a typing mistake. You can search instead.',
  },
};

export type Strings = typeof en;
export const t: Strings = en;
