import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { isStoryPage, notFutureNote } from './src/live.mjs';
import { SITE } from './src/site.ts';

// A custom domain later: set site to it and base to '/'.
const base = '/lab-to-prod';
export default defineConfig({
  site: 'https://nghiep-pham-ecosys.github.io',
  base,
  trailingSlash: 'always',
  // Note pages are built before their day (src/pages/notes/[id].astro); the sitemap lists them from that day.
  // Stories are in the sitemap only when the section is listed (src/site.ts).
  integrations: [sitemap({ filter: (page) => notFutureNote(page) && (SITE.stories.listed || !isStoryPage(page, base)) })],
  markdown: { shikiConfig: { theme: 'github-dark-dimmed' } },
});
