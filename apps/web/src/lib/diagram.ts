/**
 * Where each box and line of the connections diagram goes.
 *
 * There is no chance and no physics in it: the same answer from the API always gives the same picture.
 * Boxes stay in their column, in the order of the API. Lines that end at the same box share one track,
 * so each box has one track in the space between two columns, and one row above the boxes when a line has
 * to pass the middle column.
 */
import type { Connections } from './types';

const COLUMNS = ['reports', 'place', 'records'] as const;
/** Left edge and width of each column. The strip after the last column is for lines inside that column. */
const AT = [{ x: 0, width: 220 }, { x: 330, width: 180 }, { x: 620, width: 204 }] as const;
export const WIDTH = 860;
const [HEIGHT, SPACE, TRACK] = [96, 22, 9];

type Node = Connections['nodes'][number];
export interface Box extends Node {
  x: number;
  y: number;
  width: number;
  height: number;
}
export interface Line {
  id: string;
  d: string;
  checked: boolean;
}

export function layout(nodes: Node[], links: Connections['links']): { boxes: Box[]; lines: Line[]; height: number } {
  const column = new Map(nodes.map((n) => [n.node_id, COLUMNS.indexOf(n.column)]));
  const ends = nodes.map((n) => n.node_id).filter((id) => links.some((l) => l.dst_id === id));
  const over = ends.filter((id) => links.some((l) => l.dst_id === id && Math.abs(column.get(l.src_id)! - column.get(id)!) === 2));
  const top = over.length ? over.length * TRACK + 16 : 0;

  const filled = [0, 0, 0];
  const boxes = nodes.map((n) => {
    const c = column.get(n.node_id)!;
    return { ...n, ...AT[c]!, height: HEIGHT, y: top + (HEIGHT + SPACE) * filled[c]!++ };
  });
  const box = new Map(boxes.map((b) => [b.node_id, b]));

  /** The spaces that a line runs through: 0 and 1 are between columns, 2 is after the last one. */
  const spaces = (from: number, to: number) => (from === to ? [from === 2 ? 2 : 0] : from + to === 2 && from !== 1 ? [0, 1] : [Math.min(from, to)]);
  const users = [0, 1, 2].map((space) =>
    ends.filter((id) => links.some((l) => l.dst_id === id && spaces(column.get(l.src_id)!, column.get(id)!).includes(space))),
  );
  const track = (id: string, space: number) => {
    const start = AT[space]!.x + AT[space]!.width;
    const width = (AT[space + 1]?.x ?? WIDTH) - start;
    return Math.round(start + (width * (users[space]!.indexOf(id) + 1)) / (users[space]!.length + 1));
  };

  /** A line leaves a box at its own point. All lines that arrive at a side share one point. */
  const side = (own: number, space: number) => (space >= own ? 'right' : 'left');
  const routes = links.map((l) => {
    const [from, to] = [column.get(l.src_id)!, column.get(l.dst_id)!];
    const through = spaces(from, to);
    const [first, last] = from > to ? [through.at(-1)!, through[0]!] : [through[0]!, through.at(-1)!];
    return { ...l, first, last, out: `${l.src_id} ${side(from, first)}`, in: `${l.dst_id} ${side(to, last)}` };
  });
  const points = new Map<string, string[]>();
  const point = (at: string, key: string) => points.set(at, [...new Set([...(points.get(at) ?? []), key])]);
  for (const r of routes) point(r.in, 'in');
  for (const r of routes) point(r.out, r.link_id);
  const touch = (at: string, key: string): [number, number] => {
    const split = at.lastIndexOf(' ');
    const b = box.get(at.slice(0, split))!;
    const all = points.get(at)!;
    return [at.endsWith('right') ? b.x + b.width : b.x, Math.round(b.y + (b.height * (all.indexOf(key) + 1)) / (all.length + 1))];
  };

  const lines = routes.map((r) => {
    const [x1, y1] = touch(r.out, r.link_id);
    const [x2, y2] = touch(r.in, 'in');
    const pass = r.first === r.last ? '' : `V${over.indexOf(r.dst_id) * TRACK + 4}H${track(r.dst_id, r.last)}`;
    return {
      id: r.link_id,
      d: `M${x1} ${y1}H${track(r.dst_id, r.first)}${pass}V${y2}H${x2}`,
      checked: [r.src_id, r.dst_id].every((id) => box.get(id)!.state === 'checked'),
    };
  });
  return { boxes, lines, height: Math.max(0, ...boxes.map((b) => b.y + b.height)) + 2 };
}
