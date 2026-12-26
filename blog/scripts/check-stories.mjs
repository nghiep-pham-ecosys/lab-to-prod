// Builds copies of the blog with the synthetic chapters of tests/fixtures/stories and checks the stories section with
// its switch off and on. Run from blog/ after prebuild.py and `npm ci`: npm run check:stories
// The copies live in a temporary folder (TMPDIR), so no sample text ever enters the public content folder.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { isStoryPage } from '../src/live.mjs';

const repo = path.resolve('..');
const fixtures = path.join(repo, 'tests', 'fixtures', 'stories');
const work = fs.mkdtempSync(path.join(os.tmpdir(), 'stories-'));
const blog = path.join(work, 'blog');
let checked = '';  // the output of the last check-dist.mjs run

/** Build with these chapters and the switch as given, run check-dist.mjs, and return {file: content}. */
function build(listed, chapters, edit = () => {}) {
  for (const dir of ['src', 'dist', '.astro']) fs.rmSync(path.join(blog, dir), { recursive: true, force: true });
  fs.cpSync('src', path.join(blog, 'src'), { recursive: true, filter: (f) => !f.startsWith(path.join('src', 'content', 'stories')) });
  for (const c of chapters) fs.cpSync(path.join(fixtures, c), path.join(blog, 'src', 'content', 'stories', c), { recursive: true });
  edit(path.join(blog, 'src', 'content'));
  const site = path.join(blog, 'src', 'site.ts');
  const text = fs.readFileSync(site, 'utf8');
  if (!/stories: \{ listed: (true|false),/.test(text)) throw new Error('stories.listed not found in src/site.ts');
  fs.writeFileSync(site, text.replace(/stories: \{ listed: (true|false),/, `stories: { listed: ${listed},`));
  const env = { ...process.env, SHOW_FUTURE: '' };
  const run = (...args) => {
    try {
      return execFileSync(process.execPath, args, { cwd: blog, env, encoding: 'utf8', stdio: 'pipe' });
    } catch (e) {
      throw new Error(`listed=${listed} chapters=[${chapters}]: ${args[0]} failed\n${e.stdout}\n${e.stderr}`);
    }
  };
  run(path.join('node_modules', 'astro', 'bin', 'astro.mjs'), 'build');
  checked = run('scripts/check-dist.mjs').trim();
  console.log(`listed=${listed} chapters=[${chapters}]: ${checked}`);
  const dist = path.join(blog, 'dist');
  const files = fs.readdirSync(dist, { recursive: true, withFileTypes: true }).filter((f) => f.isFile());
  return Object.fromEntries(files.map((f) => path.join(f.parentPath, f.name)).sort()
    .map((f) => [path.relative(dist, f), fs.readFileSync(f)]));
}

const need = (cond, msg) => { if (!cond) throw new Error(msg); };
try {
  fs.mkdirSync(blog);
  for (const dir of ['content', 'brand']) fs.symlinkSync(path.join(repo, dir), path.join(work, dir));
  fs.symlinkSync(path.resolve('node_modules'), path.join(blog, 'node_modules'));
  for (const f of ['public', 'scripts', 'astro.config.mjs', 'package.json', 'tsconfig.json']) fs.cpSync(f, path.join(blog, f), { recursive: true });

  const none = build(false, []);
  const future = build(false, ['future-chapter']);
  need(Object.keys(none).join() === Object.keys(future).join(), 'a chapter before its date changed the list of built files');
  for (const [f, data] of Object.entries(none)) need(data.equals(future[f]), `a chapter before its date changed ${f}`);

  // staggered-chapter: English is live, Vietnamese is not. check-dist.mjs asserts the rest.
  // The Vietnamese sample is corrected and the English one is not; a correction does not bring a page forward.
  const correct = (content) => {
    for (const [file, day] of [['sample-chapter/vi.md', '2026-01-09'], ['staggered-chapter/vi.md', '2026-01-10']]) {
      const f = path.join(content, 'stories', file);
      fs.writeFileSync(f, fs.readFileSync(f, 'utf8').replace(/^(date: .*)$/m, `$1\nupdated: ${day}`));
    }
  };
  const off = build(false, ['sample-chapter', 'staggered-chapter', 'future-chapter'], correct);
  for (const [f, data] of Object.entries(none)) need(data.equals(off[f] ?? Buffer.alloc(0)), `an unlisted chapter changed ${f}`);
  const vi = off['stories/sample-chapter/vi/index.html'].toString();
  need(vi.includes('Mỗi sáng') && vi.includes('5 tháng 1, 2026'), 'the Vietnamese page lost its text or its date format');
  need(vi.includes('Cập nhật <time datetime="2026-01-09">9 tháng 1, 2026</time>'), 'the corrected page does not show its updated date');
  need(vi.includes('"dateModified":"2026-01-09T00:00:00.000Z"'), 'the corrected page has no dateModified');
  const en = off['stories/sample-chapter/index.html'].toString();
  need(!/Updated|dateModified/.test(en), 'a page without a correction shows an updated date');
  // Story text is all rights reserved; every other page keeps the CC BY line.
  const footer = (html) => html.toString().match(/<footer[\s\S]*?<\/footer>/)?.[0] ?? '';
  const footers = (site) => {
    for (const [f, data] of Object.entries(site).filter(([name]) => name.endsWith('.html'))) {
      const rights = f.startsWith('stories/') ? (f.endsWith('/vi/index.html') ? 'giữ toàn quyền' : 'all rights reserved') : 'Writing CC BY 4.0';
      need(footer(data).includes(rights), `${f}: the footer does not say "${rights}"`);
      need(!f.startsWith('stories/') || !footer(data).includes('CC BY'), `${f}: the footer of a story page says CC BY`);
    }
  };
  footers(off);
  // Both faces of a family need the same weight range, or the browser ignores one of them (docs/stories.md, "Fonts").
  const css = Object.entries(off).filter(([f]) => f.endsWith('.css')).map(([, data]) => data.toString()).join('');
  const added = [...vi.matchAll(/@font-face\{font-family:'(\w+)'[^}]*?font-weight:(\d+ \d+)/g)];
  need(added.length > 0, 'the Vietnamese page has no extra font faces');
  for (const [, font, weight] of added) {
    need(new RegExp(`@font-face\\{font-family:['"]?${font}['"]?;[^}]*font-weight:${weight}[;}]`).test(css), `${font}: weight range ${weight} differs from the site font`);
  }
  need(en.includes('4 January 2026'), 'the English page lost its date format');

  // Links. A story may link to a live story while the section is unlisted; nothing may link to a page that is not there
  // on the day of the link, today or later; and no other page may link to an unlisted story.
  const append = (file, text) => (content) => fs.appendFileSync(path.join(content, file), `\n${text}\n`);
  const refuse = (chapters, edit, message) => {
    let error = '';
    try { build(false, chapters, edit); } catch (e) { error = e.message; }
    need(error.includes(message), `expected a failure with "${message}", got: ${error || 'no failure'}`);
    console.log(`refused as expected: ${message}`);
  };
  const three = ['sample-chapter', 'staggered-chapter', 'future-chapter'];
  build(false, three, append('stories/staggered-chapter/en.md', 'See [the kettle](/lab-to-prod/stories/sample-chapter/) and [again](../sample-chapter/#the-window).'));
  build(false, three, append('stories/future-chapter/en.md', 'See [the kettle](/lab-to-prod/stories/sample-chapter/).'));
  refuse(three, append('stories/sample-chapter/en.md', '[Later](../future-chapter/)'), 'not there on this day: ../future-chapter/');
  // Live on 2099-01-06, one day before the chapter it links to.
  const tooEarly = append('stories/staggered-chapter/vi.md', '[Sau](/lab-to-prod/stories/future-chapter/)');
  refuse(three, tooEarly, 'on 2099-01-06: ');
  // The daily build only warns about it, so what is due today still goes out.
  const event = process.env.GITHUB_EVENT_NAME;
  process.env.GITHUB_EVENT_NAME = 'schedule';
  build(false, three, tooEarly);
  need(checked.includes('::warning::on 2099-01-06: '), 'the daily build did not warn about a later day');
  if (event === undefined) delete process.env.GITHUB_EVENT_NAME; else process.env.GITHUB_EVENT_NAME = event;
  refuse(three, append('posts/why-i-am-building-lab-to-prod-in-public.md', '[A story](/lab-to-prod/stories/sample-chapter/)'), 'unlisted stories/sample-chapter/index.html: mentioned in posts/');
  refuse(three, (content) => {
    const file = path.join(content, 'stories/future-chapter/en.md');
    fs.writeFileSync(file, fs.readFileSync(file, 'utf8').replaceAll('\n', '\r\n'));
  }, 'cannot read the date of en.md');

  const page = (p) => `https://example.org${p}`;
  need(isStoryPage(page('/base/stories/a/'), '/base') && isStoryPage(page('/stories/'), '/')
    && !isStoryPage(page('/base/posts/stories/'), '/base') && !isStoryPage(page('/base/notes/x/stories/y/'), '/base'),
  'isStoryPage must match only at the start of the site path');

  build(true, []);
  const on = build(true, ['sample-chapter', 'staggered-chapter', 'future-chapter']);
  footers(on);
  need(on['stories/index.html'], 'the stories index was not built');
  need(on['index.html'].includes('A sample chapter about a kettle'), 'a listed story is not on the home page');
  for (const [f, data] of Object.entries(on)) {
    if (/\.(html|xml)$/.test(f)) need(!/2099|not live yet|chưa tới ngày/.test(data.toString()), `text of a future version is in ${f}`);
  }
  console.log('stories ok');
} finally {
  fs.rmSync(work, { recursive: true, force: true });
}
