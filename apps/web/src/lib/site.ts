import { t } from '../strings/en';

export const REPOSITORY = 'https://github.com/ContinuityStudio/Public-Intelligence';

/** Where the read-only API is. By default the web server passes /api/ on to it, so no other site is involved. */
export const API = (process.env.PI_API_URL ?? '/api').replace(/\/$/, '');
/** The API reads the question and sends the reader to the right page, so search works without JavaScript. */
export const SEARCH_ACTION = `${API}/find`;
export const search = (text: string): string => `${SEARCH_ACTION}?q=${encodeURIComponent(text)}`;

export interface Link {
  href: string;
  label: string;
}

/** Add a link here when its page exists. The site test fails on a link to a page that is not built. */
export const HEADER_LINKS: Link[] = [
  { href: '/explore/', label: t.nav.explore },
  { href: '/compare/', label: t.nav.compare },
  { href: '/coverage/', label: t.coverage.title },
  { href: '/methods/', label: t.methods.nav },
];
export const FOOTER_LINKS: Link[] = [
  { href: '/about/', label: t.about.nav },
  { href: '/corrections/', label: t.corrections.title },
  { href: '/report/', label: t.report.title },
  { href: REPOSITORY, label: t.footer.source },
];

/** The page of one ward for a topic. */
export const wardPage = (code: string): string => `/water/ward-${Number(code)}/`;
export const connectionsPage = (code: string): string => `${wardPage(code)}connections/`;
/** How to check a stored finding, and the monthly figures of one ward for one kind of report. */
export const proofPage = (claimId: number): string => `/proof/${claimId}/`;
export const figurePage = (code: string, group: string): string => `${wardPage(code)}proof/${group.replaceAll('_', '-')}/`;
export const askPage = (topicId: string, code?: string): string =>
  `/ask/${topicId.replaceAll('_', '-')}/${code ? `ward-${Number(code)}/` : ''}`;
export const unverifiedPage = (id: number): string => `/unverified/${id}/`;
export const methodPage = (pack: string): string => `/methods/${pack}/`;
/** The method page for the address of a methods.md in the repository, or the address itself. */
export const methodLink = (url: string): string => url.replace(/^.*\/domains\/([a-z_]+)\/methods\.md$/, '/methods/$1/');
export const sourcePage = (id: string): string => `/sources/${id.replaceAll('_', '-')}/`;
export const suburbPage = (slug: string): string => `/suburb/${slug}/`;
/** The one topic that has pages of its own so far. */
export const WATER = 'water_and_sanitation';
export const MAP = '/explore/';
export const comparePage = (code: string): string => `/compare/?wards=${Number(code)}`;
/** The three-digit code of a ward, from its place_id. */
export const wardCode = (placeId: string): string => placeId.split(':').at(-1)!;
