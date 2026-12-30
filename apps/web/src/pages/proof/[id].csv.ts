import type { APIRoute } from 'astro';
import * as data from '../../lib/data';
import { claimCheck, csv } from '../../lib/proof';

export const getStaticPaths = () => data.proofs().map((found) => ({ params: { id: String(found.claim.claim_id) } }));

export const GET: APIRoute = ({ params }) => csv(claimCheck(data.proof(Number(params.id))!), data.MARKER);
