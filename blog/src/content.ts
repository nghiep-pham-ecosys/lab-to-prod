import { getCollection, type CollectionEntry } from 'astro:content';
import { isLive, type Lang } from './lib';

const byDateDesc = (a: { data: { date: Date } }, b: { data: { date: Date } }) => +b.data.date - +a.data.date;

export const livePosts = async () =>
  (await getCollection('posts', (p) => !p.data.draft && isLive(p.data.date))).sort(byDateDesc);

export const liveNotes = async () => (await getCollection('notes', (n) => isLive(n.data.date))).sort(byDateDesc);

export type Chapter = { slug: string } & Partial<Record<Lang, CollectionEntry<'stories'>>>;

/** Chapters with at least one live language, newest first. A language whose date has not come is left out. */
export const liveStories = async (): Promise<Chapter[]> => {
  const chapters = new Map<string, Chapter>();
  for (const entry of (await getCollection('stories', (s) => isLive(s.data.date))).sort(byDateDesc)) {
    const [slug, lang] = entry.id.split('/') as [string, Lang];
    chapters.set(slug, { ...(chapters.get(slug) ?? { slug }), [lang]: entry });
  }
  return [...chapters.values()];
};
