// Smoke test of the built site: run after `astro build`.
import fs from 'node:fs';
import path from 'node:path';
import YAML from 'yaml';
import { isLiveDay, noteDay } from '../src/live.mjs';

const dist = path.resolve('dist');
const base = '/lab-to-prod';
const fail = [];
const need = (cond, msg) => { if (!cond) fail.push(msg); };
const read = (p) => fs.readFileSync(path.join(dist, p), 'utf8');

for (const p of ['index.html', 'notes/index.html', 'posts/index.html', 'series/index.html', 'about/index.html',
  '404.html', 'rss.xml', 'sitemap-index.xml', 'robots.txt', 'og/default.png', 'favicon.png']) {
  need(fs.existsSync(path.join(dist, p)), `missing ${p}`);
}

const pages = [];
(function walk(dir) {
  for (const f of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, f.name);
    if (f.isDirectory()) walk(p);
    else if (f.name.endsWith('.html')) pages.push(p);
  }
})(dist);

for (const page of pages) {
  const html = fs.readFileSync(page, 'utf8');
  const rel = path.relative(dist, page);
  need(/<title>[^<]{10,}<\/title>/.test(html), `${rel}: no title`);
  need(/<meta name="description" content="[^"]{50,}"/.test(html), `${rel}: description missing or too short`);
  need(html.includes('rel="canonical"'), `${rel}: no canonical link`);
  need(html.includes('property="og:image"'), `${rel}: no og:image`);
  for (const [, href] of html.matchAll(/(?:href|src)="(\/[^"#?]*)/g)) {
    if (!href.startsWith(`${base}/`)) { fail.push(`${rel}: link ${href} is outside the base path`); continue; }
    const target = path.join(dist, href.slice(base.length));
    const ok = fs.existsSync(target) && (fs.statSync(target).isFile() || fs.existsSync(path.join(target, 'index.html')));
    need(ok, `${rel}: broken link ${href}`);
  }
  for (const [, img] of html.matchAll(/property="og:image" content="https?:\/\/[^/]+([^"]+)"/g)) {
    need(fs.existsSync(path.join(dist, img.slice(base.length))), `${rel}: og:image ${img} does not exist`);
  }
}

const articles = pages.filter((p) => /dist\/posts\/[^/]+\/index\.html$/.test(p));
need(articles.length >= 1, 'no article page was built');
for (const a of articles) {
  const html = fs.readFileSync(a, 'utf8');
  need(html.includes('"@type":"Article"'), `${path.relative(dist, a)}: no Article structured data`);
}
need(read('rss.xml').includes('<item>'), 'rss.xml has no items');
need(read('robots.txt').includes('sitemap-index.xml'), 'robots.txt does not point to the sitemap');

// Notes (lab-to-prod#125). Every approved or published post folder has its note page and image, even before
// its day, so a scheduled link to it works. Before its day the page has noindex and no other page, rss.xml or
// sitemap links to it. On and after its day it has no noindex and the notes index, rss.xml and sitemap list it.
const contentRoot = path.resolve('..', 'content');
const notes = [];
for (const week of fs.readdirSync(contentRoot).filter((d) => /^\d{4}-W\d{2}$/.test(d)).sort()) {
  for (const folder of fs.readdirSync(path.join(contentRoot, week)).sort()) {
    const file = path.join(contentRoot, week, folder, 'post.md');
    if (!fs.existsSync(file)) continue;
    const m = fs.readFileSync(file, 'utf8').match(/^---\n([\s\S]*?)\n---\n/);
    const meta = (m && YAML.parse(m[1])) ?? {};
    if (!['approved', 'published'].includes(meta.status)) continue;
    notes.push({ id: folder, image: fs.existsSync(path.join(contentRoot, week, folder, 'image.png')) });
  }
}
const sitemaps = fs.readdirSync(dist).filter((f) => /^sitemap-\d+\.xml$/.test(f)).map(read).join('\n');
const rssXml = read('rss.xml');
const notesIndex = read('notes/index.html');
const noindex = /<meta name="robots" content="noindex"/;
let future = 0;
for (const { id, image } of notes) {
  const page = `notes/${id}/index.html`;
  if (!fs.existsSync(path.join(dist, page))) { fail.push(`note ${id}: no page ${page}`); continue; }
  need(!image || fs.existsSync(path.join(dist, 'notes', `${id}.png`)), `note ${id}: no image notes/${id}.png`);
  const html = read(page);
  const link = `${base}/notes/${id}/`;
  const day = noteDay(id);
  if (day && !isLiveDay(day)) {
    future += 1;
    need(noindex.test(html), `future note ${id}: page has no noindex`);
    need(!rssXml.includes(link), `future note ${id}: listed in rss.xml`);
    need(!sitemaps.includes(link), `future note ${id}: listed in the sitemap`);
    for (const other of pages) {
      if (path.relative(dist, other) !== page && fs.readFileSync(other, 'utf8').includes(link)) {
        fail.push(`future note ${id}: linked from ${path.relative(dist, other)}`);
      }
    }
  } else {
    need(!noindex.test(html), `live note ${id}: page has noindex`);
    need(notesIndex.includes(`href="${link}"`), `live note ${id}: not on notes/index.html`);
    need(rssXml.includes(link), `live note ${id}: not in rss.xml`);
    need(sitemaps.includes(link), `live note ${id}: not in the sitemap`);
  }
}

if (fail.length) {
  console.error(fail.map((f) => `FAIL ${f}`).join('\n'));
  process.exit(1);
}
console.log(`dist ok: ${pages.length} pages, ${articles.length} article(s), ${notes.length} note(s), ${future} before their day`);
