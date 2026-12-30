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
];
export const FOOTER_LINKS: Link[] = [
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
export const suburbPage = (slug: string): string => `/suburb/${slug}/`;
/** The one topic that has pages of its own so far. */
export const WATER = 'water_and_sanitation';
export const MAP = '/explore/';
export const comparePage = (code: string): string => `/compare/?wards=${Number(code)}`;
/** The three-digit code of a ward, from its place_id. */
export const wardCode = (placeId: string): string => placeId.split(':').at(-1)!;
