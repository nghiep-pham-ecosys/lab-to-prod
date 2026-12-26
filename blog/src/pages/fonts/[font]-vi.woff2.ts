import fs from 'node:fs';
import path from 'node:path';
import type { APIContext } from 'astro';
import { liveStories } from '../../content';
import { BRAND } from '../../lib';

// The Vietnamese letters of the brand fonts, for components/StoryFonts.astro. An endpoint rather than a CSS import or
// public/: those would add the files to the site even with no story on it.
export async function getStaticPaths() {
  const fonts = (await liveStories()).length > 0 ? [...new Set(Object.values(BRAND.fonts))] : [];
  return fonts.map((font) => ({ params: { font } }));
}

export function GET({ params }: APIContext) {
  return new Response(new Uint8Array(fs.readFileSync(path.resolve('src/assets/fonts', `${params.font}-vi.woff2`))));
}
