/** The strength of a colour. It is the same in every month, so months can be compared. Used by the site and by a script. */
import type { Shade } from './map';
import type { Mark } from './types';

export const strength = (mark: Mark, ratio: number | null): Shade =>
  mark === 'above' && ratio !== null && ratio >= 1.5
    ? 'above-strong'
    : mark === 'below' && ratio !== null && ratio <= 0.5
      ? 'below-strong'
      : mark;
