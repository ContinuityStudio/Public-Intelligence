import { t } from '../strings/en';

export const REPOSITORY = 'https://github.com/ContinuityStudio/Public-Intelligence';

/** The API reads the question and sends the reader to the right page, so search works without JavaScript. */
export const SEARCH_ACTION = '/find';

export interface Link {
  href: string;
  label: string;
}

/** Add a link here when its page exists. The site test fails on a link to a page that is not built. */
export const HEADER_LINKS: Link[] = [];
export const FOOTER_LINKS: Link[] = [{ href: REPOSITORY, label: t.footer.source }];

/**
 * Which data this build shows. `public` is released findings only and is the only mode that may go live.
 * The other two put a notice on every page.
 */
export type DataMode = 'public' | 'preview' | 'sample';
const mode = process.env.PI_WEB_DATA ?? 'public';
if (!['public', 'preview', 'sample'].includes(mode)) throw new Error(`PI_WEB_DATA: unknown mode "${mode}"`);
export const DATA_MODE = mode as DataMode;
