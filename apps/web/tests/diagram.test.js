// The connections diagram: the same data always gives the same picture, and no line runs through a box.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { layout } from '../src/lib/diagram.ts';

const node = (id, column, state = 'checked') => ({ node_id: id, node_type: 'X', label: id, note: null, column, state });
const link = (src, dst) => ({ link_id: `${src}|${dst}`, src_id: src, dst_id: dst });
const NODES = [
  ...['a', 'b', 'c', 'topic'].map((id) => node(id, 'reports')), node('ward', 'place'), node('city', 'place'),
  ...['s1', 's2', 'owner'].map((id) => node(id, 'records')), node('gone', 'records', 'missing'),
];
const LINKS = [
  ...['a', 'b', 'c'].flatMap((x) => [link(x, 's1'), link(x, 's2'), link(x, 'ward'), link(x, 'topic')]),
  link('ward', 'city'), link('s1', 'city'), link('s1', 'topic'), link('owner', 'topic'), link('s1', 'owner'), link('s2', 'owner'), link('s2', 'gone'),
];

/** The corners of a path made of M, H and V. */
function corners(d) {
  let [x, y] = [0, 0];
  return [...d.matchAll(/([MHV])(-?[\d.]+)(?: (-?[\d.]+))?/g)].map(([, kind, one, two]) => {
    if (kind === 'M') [x, y] = [+one, +two];
    else if (kind === 'H') x = +one;
    else y = +one;
    return [x, y];
  });
}

test('the same data gives the same layout', () => {
  assert.deepEqual(layout(NODES, LINKS), layout(structuredClone(NODES), structuredClone(LINKS)));
});

test('every line starts and ends at its own boxes and passes through none', () => {
  const { boxes, lines, height } = layout(NODES, LINKS);
  assert.equal(lines.length, LINKS.length);
  const at = Object.fromEntries(boxes.map((b) => [b.node_id, b]));
  for (const line of lines) {
    const all = corners(line.d);
    const [src, dst] = line.id.split('|').map((id) => at[id]);
    for (const [[x, y], b] of [[all[0], src], [all.at(-1), dst]]) {
      assert.ok((x === b.x || x === b.x + b.width) && y > b.y && y < b.y + b.height, `${line.id} misses its box`);
    }
    for (let i = 1; i < all.length; i += 1) {
      const [[x1, y1], [x2, y2]] = [all[i - 1], all[i]];
      for (const b of boxes) {
        const inside = Math.max(x1, x2) > b.x && Math.min(x1, x2) < b.x + b.width && Math.max(y1, y2) > b.y && Math.min(y1, y2) < b.y + b.height;
        assert.ok(!inside, `${line.id} runs through ${b.node_id}`);
      }
      assert.ok([x1, x2].every((x) => x >= 0 && x <= 860) && [y1, y2].every((y) => y >= 0 && y <= height), `${line.id} leaves the picture`);
    }
  }
});

test('a line to a record that is missing is dashed', () => {
  const { lines } = layout(NODES, LINKS);
  assert.deepEqual(lines.filter((l) => !l.checked).map((l) => l.id), ['s2|gone']);
});

test('nothing to draw is not an error', () => assert.deepEqual(layout([], []), { boxes: [], lines: [], height: 2 }));
