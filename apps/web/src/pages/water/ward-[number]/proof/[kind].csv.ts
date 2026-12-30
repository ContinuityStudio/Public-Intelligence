import type { APIRoute } from 'astro';
import * as data from '../../../../lib/data';
import { csv, figureCheck } from '../../../../lib/proof';

export const getStaticPaths = () =>
  data.figures().map(({ code, group }) => ({ params: { number: String(Number(code)), kind: group.replaceAll('_', '-') } }));

export const GET: APIRoute = ({ params }) =>
  csv(figureCheck(data.figure(params.number!.padStart(3, '0'), params.kind!.replaceAll('-', '_'))!), data.MARKER);
