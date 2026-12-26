// Smoke test of the built site: run after `astro build`. With stories in the repository it also builds and checks the
// site as it will be on each later day that a story or an article appears, so a pull request fails now, not then.
//   node scripts/check-dist.mjs          check dist/ and the later days
//   node scripts/check-dist.mjs <dir>    check only this build (used for the later days)
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import YAML from 'yaml';
import { isLiveDay, noteDay } from '../src/live.mjs';
import { SITE } from '../src/site.ts';

const dist = path.resolve(process.argv[2] ?? 'dist');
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

const articles = pages.filter((p) => /^posts\/[^/]+\/index\.html$/.test(path.relative(dist, p)));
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

// Stories (docs/stories.md). A language of a chapter has no page and no trace on the site before its date. From its
// date its page exists; while the section is unlisted (src/site.ts) the page has noindex and only pages of live stories
// lead to it. Once listed, the stories index and the sitemap have it, and the RSS feed has the English one.
const listed = SITE.stories.listed;
const storiesRoot = path.resolve('src/content/stories');
const chapters = fs.existsSync(storiesRoot) ? fs.readdirSync(storiesRoot).sort() : [];
const texts = [...pages.map((p) => path.relative(dist, p)), 'rss.xml', ...fs.readdirSync(dist).filter((f) => /^sitemap-\d+\.xml$/.test(f))]
  .map((rel) => ({ rel, text: read(rel) }));
// A mention of exactly this page, with or without the last slash, as a link (also to a heading in it) or as text.
const has = (text, link) => new RegExp(`${link.replace(/\/$/, '')}/?["'<#?]`).test(text);
const storyDays = [];
const expected = new Set(listed ? ['stories/index.html'] : []);
let liveStoryPages = 0;
for (const slug of chapters) {
  const versions = ['en', 'vi'].map((lang) => {
    const m = fs.readFileSync(path.join(storiesRoot, slug, `${lang}.md`), 'utf8').match(/^---\n([\s\S]*?)\n---\n/);
    const day = String((m && YAML.parse(m[1]))?.date);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || Number.isNaN(Date.parse(day))) {
      console.error(`FAIL story ${slug}: cannot read the date of ${lang}.md (front matter with date: YYYY-MM-DD, no CR characters)`);
      process.exit(1);
    }
    storyDays.push(day);
    const dir = `stories/${slug}/${lang === 'vi' ? 'vi/' : ''}`;
    return { lang, page: `${dir}index.html`, link: `${base}/${dir}`, live: isLiveDay(day) };
  });
  for (const { lang, page, link, live } of versions) {
    const other = versions.find((v) => v.lang !== lang);
    if (!live) {
      for (const { rel, text } of texts) need(!has(text, link), `future story ${slug} (${lang}): mentioned in ${rel}`);
      continue;
    }
    expected.add(page);
    if (!fs.existsSync(path.join(dist, page))) { fail.push(`live story ${slug} (${lang}): no page ${page}`); continue; }
    liveStoryPages += 1;
    const html = read(page);
    need(html.includes(`<html lang="${lang}"`), `${page}: html lang is not ${lang}`);
    for (const v of versions) {
      const tag = new RegExp(`<link rel="alternate" hreflang="${v.lang}" href="https?://[^/"]+${v.link}"`);
      need(tag.test(html) === other.live, `${page}: hreflang ${v.lang} is ${other.live ? 'missing' : 'there without its pair'}`);
    }
    need(html.includes(`<a href="${other.link}"`) === other.live, `${page}: wrong link to the ${other.lang} version`);
    need(noindex.test(html) === !listed, `${page}: noindex does not match stories.listed`);
    if (listed) {
      need(read('stories/index.html').includes(`href="${link}"`), `${page}: not on stories/index.html`);
      need(has(sitemaps, link), `${page}: not in the sitemap`);
      need(has(rssXml, link) === (lang === 'en'), `${page}: rss.xml must have the English version only`);
    } else {
      // Story pages may link to each other: their own pages are unlisted too.
      for (const { rel, text } of texts) need(rel.startsWith('stories/') || !has(text, link), `unlisted ${page}: mentioned in ${rel}`);
    }
  }
}
for (const { rel, text } of texts) {
  if (rel.startsWith('stories/')) need(expected.has(rel), `${rel}: a stories page that should not be built`);
  if (!rel.endsWith('.html')) continue;
  const menu = text.match(/<nav class="main"[\s\S]*?<\/nav>/)?.[0] ?? '';
  need(menu.includes(`href="${base}/stories/"`) === listed, `${rel}: menu link does not match stories.listed`);
  // Links into the section in any form (relative, or with the full site address) lead to a page of this build.
  const here = text.match(/<link rel="canonical" href="([^"]+)"/)?.[1];
  for (const [, href] of here ? text.matchAll(/<a\s[^>]*?href="([^"]*)"/g) : []) {
    if (!URL.canParse(href, here)) continue;
    const to = new URL(href, here);
    if (to.origin !== new URL(here).origin || !/^\/stories(\/|$)/.test(to.pathname.slice(base.length))) continue;
    need(fs.existsSync(path.join(dist, to.pathname.slice(base.length), 'index.html')), `${rel}: link to a story page that is not there on this day: ${href}`);
  }
}
const viFonts = fs.readdirSync(path.join(dist, 'fonts')).filter((f) => f.endsWith('-vi.woff2'));
need((viFonts.length > 0) === (liveStoryPages > 0),
  'the Vietnamese fonts must be on the site only with a live story');

// The later days. Every pull request that touches the blog runs this, so what is merged also holds on its day.
// The daily build only warns: a fault on a later day must not hold back what is due today.
const daily = process.env.GITHUB_EVENT_NAME === 'schedule';
const laterFail = [];
const later = new Set();
if (!process.argv[2] && storyDays.length > 0) {
  const articleDays = fs.readdirSync('src/content/posts').filter((f) => f.endsWith('.md'))
    .map((f) => fs.readFileSync(path.join('src/content/posts', f), 'utf8').match(/^date:\s*["']?(\d{4}-\d{2}-\d{2})/m)?.[1]);
  for (const day of [...storyDays, ...articleDays].sort()) if (day && !isLiveDay(day)) later.add(day);
}
for (const day of later) {
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'dist-'));
  const clock = pathToFileURL(path.resolve('scripts/clock.mjs')).href;
  const env = { ...process.env, BUILD_DAY: day, NODE_OPTIONS: `${process.env.NODE_OPTIONS ?? ''} --import ${clock}`.trim() };
  for (const args of [['node_modules/astro/bin/astro.mjs', 'build', '--outDir', out], ['scripts/check-dist.mjs', out]]) {
    const run = spawnSync(process.execPath, args, { env, encoding: 'utf8' });
    if (run.status === 0) continue;
    const lines = `${run.stdout}\n${run.stderr}`.trim().split('\n');
    const fails = lines.filter((l) => l.startsWith('FAIL ')).map((l) => l.slice(5));
    laterFail.push(...(fails.length > 0 ? fails : [`${args[0]} failed: ${lines.slice(-15).join('\n')}`]).map((l) => `on ${day}: ${l}`));
    break;
  }
  fs.rmSync(out, { recursive: true, force: true });
}
if (daily) for (const f of laterFail) console.log(`::warning::${f.replaceAll('\n', '%0A')}`);
else fail.push(...laterFail);

if (fail.length) {
  console.error(fail.map((f) => `FAIL ${f}`).join('\n'));
  process.exit(1);
}
console.log(`dist ok: ${pages.length} pages, ${articles.length} article(s), ${notes.length} note(s), ${future} before their day, ${liveStoryPages} story page(s)${later.size ? `, also checked as of ${[...later].join(', ')}` : ''}`);
