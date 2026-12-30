/** Draws the wards as SVG paths, and decides how a ward is shaded. No map library and no tiles. */
import type { WardPoint, Wards } from './types';

const KM_PER_DEGREE = 110.9; // of latitude, near Cape Town
const SHRINK = Math.cos((33.9 * Math.PI) / 180); // a degree of longitude is shorter by this much

export interface View {
  /** The longitude and latitude at the top left corner, and the pixels per degree of latitude. */
  west: number;
  north: number;
  scale: number;
}

/** A view in which every ward fits inside the box, against its right side. The sea needs the room on the left. */
export function fit(wards: Wards, box: { x: number; y: number; width: number; height: number }): View {
  const points = wards.features.flatMap((f) => f.geometry.coordinates.flat(2));
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  const [west, east] = [Math.min(...xs), Math.max(...xs)];
  const [south, north] = [Math.min(...ys), Math.max(...ys)];
  const scale = Math.min(box.width / ((east - west) * SHRINK), box.height / (north - south));
  const left = box.x + box.width - (east - west) * SHRINK * scale;
  const top = box.y + (box.height - (north - south) * scale) / 2;
  return { scale, west: west - left / (SHRINK * scale), north: north + top / scale };
}

/** A view where the wards fill a width and end at `bottom`. `whole` is the viewBox that shows every ward. */
export function box(wards: Wards, at: { x: number; width: number; bottom: number }): { view: View; whole: string } {
  const points = wards.features.flatMap((f) => f.geometry.coordinates.flat(2));
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  const [west, east] = [Math.min(...xs), Math.max(...xs)];
  const [south, north] = [Math.min(...ys), Math.max(...ys)];
  const scale = at.width / ((east - west) * SHRINK);
  const top = at.bottom - (north - south) * scale;
  const height = at.bottom - top + 40;
  const width = (height * 1440) / 780;
  return {
    view: { scale, west: west - at.x / (SHRINK * scale), north: north + top / scale },
    whole: [at.x + at.width / 2 - width / 2, top - 20, width, height].map(round).join(' '),
  };
}

/**
 * A view of some points in the middle of a box. The box is never narrower than `least` kilometres, so that a
 * small ward is not drawn so large that a cell looks like one address.
 */
export function centred(points: readonly (readonly [number, number])[], box: { width: number; height: number }, pad: number, least: number): View {
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  const [west, east] = [Math.min(...xs), Math.max(...xs)];
  const [south, north] = [Math.min(...ys), Math.max(...ys)];
  const scale = Math.min(
    (box.width - 2 * pad) / ((east - west) * SHRINK),
    (box.height - 2 * pad) / (north - south),
    (box.width * KM_PER_DEGREE) / least,
  );
  return {
    scale,
    west: (west + east) / 2 - box.width / 2 / (SHRINK * scale),
    north: (north + south) / 2 + box.height / 2 / scale,
  };
}

const round = (n: number): number => Math.round(n * 10) / 10;

export const project = (view: View, [x, y]: readonly [number, number]): [number, number] => [
  round((x - view.west) * SHRINK * view.scale),
  round((view.north - y) * view.scale),
];

export const kilometres = (view: View, km: number): number => round((km / KM_PER_DEGREE) * view.scale);

export interface Shape {
  code: string;
  name: string;
  d: string;
  /** The middle of the largest part, for a line to a label. */
  centre: [number, number];
}

export function shapes(wards: Wards, view: View): Shape[] {
  return wards.features.map((f) => {
    let largest = 0;
    let centre: [number, number] = [0, 0];
    const rings = f.geometry.coordinates.flatMap((polygon) =>
      polygon.map((ring, i) => {
        const corners = ring.map((p) => project(view, p));
        if (i === 0) {
          const [size, middle] = areaAndMiddle(corners);
          if (size > largest) [largest, centre] = [size, middle];
        }
        return `M${corners.map((c) => c.join(' ')).join('L')}Z`;
      }),
    );
    return { code: f.properties.ward_code, name: f.properties.name, d: rings.join(''), centre };
  });
}

function areaAndMiddle(ring: [number, number][]): [number, [number, number]] {
  let [area, x, y] = [0, 0, 0];
  for (let i = 0; i < ring.length - 1; i += 1) {
    const [ax, ay] = ring[i]!;
    const [bx, by] = ring[i + 1]!;
    const cross = ax * by - bx * ay;
    area += cross;
    x += (ax + bx) * cross;
    y += (ay + by) * cross;
  }
  return area === 0 ? [0, ring[0]!] : [Math.abs(area / 2), [round(x / (3 * area)), round(y / (3 * area))]];
}

export type Shade =
  | 'below-strong' | 'below' | 'within' | 'above' | 'above-strong'
  | 'provisional' | 'hidden' | 'missing';

/**
 * Colour is only for wards outside their own expected range. A small ward can have twice its usual reports by
 * chance, so its ratio alone never gives it a colour.
 */
export function shade(point: Pick<WardPoint, 'ratio' | 'band'> | undefined): Shade {
  if (!point || point.ratio.state === 'missing') return 'missing';
  if (point.ratio.state === 'hidden') return 'hidden';
  if (point.ratio.provisional || !point.band) return 'provisional';
  if (point.band === 'above') return point.ratio.value >= 1.5 ? 'above-strong' : 'above';
  if (point.band === 'below') return point.ratio.value <= 0.5 ? 'below-strong' : 'below';
  return 'within';
}

/** The small map beside a list of wards. */
export const SMALL = { x: 16, y: 16, width: 388, height: 468, size: { width: 420, height: 500 } };

let small: Shape[] | undefined;
/** Every ward on the small map. Worked out once, because hundreds of pages use it. */
export const smallShapes = (wards: Wards): Shape[] => (small ??= shapes(wards, fit(wards, SMALL)));
