import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import { notFutureNote } from './src/live.mjs';

// A custom domain later: set site to it and base to '/'.
export default defineConfig({
  site: 'https://nghiep-pham-ecosys.github.io',
  base: '/lab-to-prod',
  trailingSlash: 'always',
  // Note pages are built before their day (src/pages/notes/[id].astro); the sitemap lists them from that day.
  integrations: [sitemap({ filter: notFutureNote })],
  markdown: { shikiConfig: { theme: 'github-dark-dimmed' } },
});
