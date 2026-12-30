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

/** The page of one ward for a topic. */
export const wardPage = (code: string): string => `/water/ward-${Number(code)}/`;
