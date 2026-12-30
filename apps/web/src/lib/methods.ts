/**
 * The method pages, made from the methods.md of each topic pack at build time. The text is never copied by hand.
 * Links to other files of the project go to the repository, and a source is named by its title.
 */
import * as data from './data';
import { methodPage, REPOSITORY, sourcePage } from './site';

interface Markdown {
  compiledContent: () => string | Promise<string>;
  getHeadings: () => { depth: number; slug: string; text: string }[];
}
const files = import.meta.glob<Markdown>('../../../../domains/*/methods.md', { eager: true });

export interface Method {
  pack: string;
  title: string;
  headings: { slug: string; text: string }[];
  html: string;
  /** The file in the repository. */
  file: string;
}

const escape = (text: string) => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('"', '&quot;');
const BIAS = /^(Source bias: )([a-z0-9_]+)$/;
const biasName = (text: string) => text.replace(BIAS, (_, label, id) => label + (data.source(id)?.title ?? id));

async function read(path: string, page: Markdown): Promise<Method> {
  const pack = path.split('/').at(-2)!;
  const folder = `${REPOSITORY}/blob/main/domains/${pack}/`;
  const all = page.getHeadings();
  const html = (await page.compiledContent())
    .replace(/<h1[\s\S]*?<\/h1>/, '')
    .replace(/href="(?!https?:|#|mailto:)([^"]+)"/g, (_, to) => `href="${new URL(to, folder)}"`)
    .replace(/(<h2 id="source-bias-[^>]*>)Source bias: ([a-z0-9_]+)(<\/h2>)/g, (whole, open, id, close) => {
      const found = data.source(id);
      return found ? `${open}Source bias: <a href="${sourcePage(id)}">${escape(found.title)}</a>${close}` : whole;
    });
  return {
    pack,
    title: all.find((h) => h.depth === 1)!.text,
    headings: all.filter((h) => h.depth === 2).map(({ slug, text }) => ({ slug, text: biasName(text) })),
    html,
    file: `${folder}methods.md`,
  };
}

export const methods = (): Promise<Method[]> => Promise.all(Object.entries(files).map(([path, page]) => read(path, page)));

/** What the methods say about the bias of one source: the page, the place on it and the text. */
export async function biasOf(sourceId: string): Promise<{ title: string; href: string; html: string }[]> {
  return (await methods()).flatMap(({ pack, title, html }) => {
    const slug = `source-bias-${sourceId}`;
    const section = html.split(/(?=<h2 )/).find((part) => part.startsWith(`<h2 id="${slug}"`));
    return section ? [{ title, href: `${methodPage(pack)}#${slug}`, html: section.replace(/^<h2[\s\S]*?<\/h2>/, '') }] : [];
  });
}
