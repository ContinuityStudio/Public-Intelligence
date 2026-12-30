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

  nav: { label: 'Main', language: 'English', languageLabel: 'Language:' },
  footer: { label: 'About this site', source: 'Source code' },

  search: {
    label: 'Search by suburb, ward or question',
    placeholder: 'Suburb, ward or question',
    submit: 'Search',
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

  chart: { method: 'Method', download: 'Download' },

  home: {
    title: 'What do public records say about your area?',
    lead: 'Search for a suburb, a ward or a question about public services in Cape Town.',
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
