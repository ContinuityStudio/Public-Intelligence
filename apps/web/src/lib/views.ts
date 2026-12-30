/**
 * The four reading views of a result page (03, section 8).
 *
 * A view changes the order of the blocks, one line of guidance, and which details start open. Every view
 * holds the same blocks, so nobody loses a figure or a caveat. The site test compares the four pages.
 */
import { t } from '../strings/en';
import { wardPage } from './site';

export type Block = 'trend' | 'care' | 'charts' | 'explain' | 'timeline' | 'findings' | 'quote' | 'sources' | 'unverified';
export type ViewId = 'resident' | 'journalist' | 'councillor' | 'researcher';

export interface View {
  id: ViewId;
  label: string;
  /** What this reader usually wants to know. */
  guide: string;
  blocks: Block[];
  /** Blocks whose details start open. They can be opened in every view. */
  open: Block[];
}

const ORDER: Record<ViewId, Pick<View, 'blocks' | 'open'>> = {
  resident: {
    blocks: ['trend', 'care', 'charts', 'explain', 'timeline', 'findings', 'quote', 'sources', 'unverified'],
    open: [],
  },
  journalist: {
    blocks: ['quote', 'sources', 'care', 'findings', 'trend', 'charts', 'explain', 'timeline', 'unverified'],
    open: ['quote', 'findings', 'sources'],
  },
  councillor: {
    blocks: ['charts', 'care', 'trend', 'explain', 'timeline', 'findings', 'quote', 'sources', 'unverified'],
    open: [],
  },
  researcher: {
    blocks: ['sources', 'care', 'trend', 'findings', 'charts', 'explain', 'timeline', 'quote', 'unverified'],
    open: ['findings', 'sources'],
  },
};

export const VIEWS: View[] = (Object.keys(ORDER) as ViewId[]).map((id) => ({ id, ...t.views[id], ...ORDER[id] }));

/** The first view has the short address. */
export const viewPage = (code: string, id: ViewId): string =>
  id === 'resident' ? wardPage(code) : `${wardPage(code)}${id}/`;
