import rss from '@astrojs/rss';
import type { APIContext } from 'astro';
import { SITE } from '../site';
import { storyPath, url } from '../lib';
import { liveNotes, livePosts, liveStories } from '../content';

export async function GET(context: APIContext) {
  // The feed is in English, so a listed story enters it with its English version.
  const stories = SITE.stories.listed ? await liveStories() : [];
  const items = [
    ...(await livePosts()).map((p) => ({ e: p, link: url(`/posts/${p.id}/`), categories: [p.data.series, ...p.data.tags] })),
    ...(await liveNotes()).map((n) => ({ e: n, link: url(`/notes/${n.id}/`), categories: [n.data.series, ...n.data.tags] })),
    ...stories.flatMap((c) => (c.en ? [{ e: c.en, link: url(storyPath(c.slug, 'en')), categories: ['stories'] }] : [])),
  ].sort((a, b) => +b.e.data.date - +a.e.data.date);
  return rss({
    title: SITE.title,
    description: SITE.description,
    site: new URL(url('/'), context.site).toString(),
    items: items.map(({ e, link, categories }) => ({
      title: e.data.title,
      description: e.data.description,
      pubDate: e.data.date,
      link,
      categories,
    })),
    customData: '<language>en</language>',
  });
}
