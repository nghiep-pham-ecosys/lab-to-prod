# Stories

Long essays on the blog, in English and Vietnamese. They are apart from the technical notes and articles and outside
the Mon/Wed/Fri pipeline: no calendar item, no `work:`, no judge, no social post. `tests/test_stories.py` checks that
the publisher and the automerge gate ignore them.

## A chapter

One folder per chapter: `blog/src/content/stories/<slug>/`. The slug is lowercase words joined by hyphens. The folder
holds exactly three files:

| File | What | Page |
| --- | --- | --- |
| `en.md` | the English text | `/stories/<slug>/` |
| `vi.md` | the Vietnamese text | `/stories/<slug>/vi/` |
| `approval.yaml` | the author's approval of both texts | none |

`en.md` and `vi.md` start with the same three keys, and no others except `updated` after a correction (below):

```yaml
---
title: "At most 70 characters"
description: "50 to 160 characters, for search results and link previews"
date: 2030-01-31
---
```

Each language has its own `date`. Its page is built from that day on (Asia/Ho_Chi_Minh), like the articles. Before it,
the site has no page, title or link for that language. When both are live, each page links to the other and carries
`hreflang` for both. A chapter is text only: images are not supported yet.

**Warning: this repository is public.** The text of a chapter can be read on GitHub from the moment its branch is pushed,
whatever its date. The date only decides when the page appears on the site.

**Rights.** The text of the stories is all rights reserved; the rest of the blog stays CC BY 4.0. The footer of the
chapter pages and of `/stories/` says so, and `LICENSE-content` names this folder as the exception.

### Links to a chapter

- A story may link to another story whose page is live on the day of the link, also while the section is unlisted.
- Nothing may link to a chapter dated later than the page that holds the link.
- While the section is unlisted, no page outside it may link to a chapter.

`blog/scripts/check-dist.mjs` checks this for today and for each later day on which a chapter or an article appears: it
builds the site as of that day. A link that would break later fails the pull request now; the daily
build only warns about a later day, so it still publishes what is due.

## Approval

`approval.yaml` records that the author approved exactly this text:

```yaml
approved: 2030-01-30
digest: <output of the command below>
```

```bash
uv run --with-requirements tools/requirements.txt python tools/validate.py --story-digest blog/src/content/stories/<slug>
```

The digest covers the slug (the folder name, so the address) and both files, front matter included. Renaming the folder
needs a new approval. Only the author approves; an agent writes this file only after his
explicit yes to the final text. `tools/validate.py` fails a chapter when:

- a language, `approval.yaml` or the approval date is missing;
- the approval date is in the future, or after the earlier of the two publish dates;
- the digest does not match, so any change to the slug, text, title or date needs a new approval;
- the title or description is not text, or is outside the limits above (the same as in `blog/src/content.config.ts`);
- a file has CR characters (Windows line endings), or the `stories` folder or a file in it is a symbolic link;
- the folder holds another file, or the front matter has other keys;
- the dates of a correction break the rules below;
- `approval.yaml` has a key other than `approved`, `correction` and `digest`;
- accented letters are not in Unicode NFC form (the web fonts hold the composed letters).

### Corrections

A published chapter can be corrected. The correction needs its own approval by the author, and the page shows its day.

1. Change the text and add `updated` to the front matter of each corrected language. `date` stays as it is.
2. After the author's yes to the new text, add `correction` to `approval.yaml` and replace the digest. `approved` stays:
   it is the first approval.

```yaml
# en.md
date: 2030-01-31
updated: 2030-02-10
```

```yaml
# approval.yaml
approved: 2030-01-30
correction: 2030-02-09
digest: <output of the command above, run again>
```

A later correction replaces both dates. The page shows "Updated ..." or "Cập nhật ..." next to the publish date and sets
`dateModified`. Only `date` decides when a page appears. `tools/validate.py` refuses:

- `updated` without `correction`, or `correction` without `updated`;
- an `updated` or `correction` that is not a plain date or is in the future;
- `updated` before the `date` of the same file;
- `correction` before `approved`, or after the newest `updated`.

`updated` is the day the correction is merged, so the check fails before that day.

The validator has no history, so the reviewer checks two things: a published text that changed has both dates, and a
later correction moved both. One case has no format yet: changing a language that is not live while the other one is.
Wait until both are live, then correct it.

**A chapter is always merged by hand.** `automerge.yml` stops with an error when its pull request touches
`blog/src/content/stories/`.

## The switch

`stories.listed` in `blog/src/site.ts` is the one switch. The default is `false`.

| | `false` | `true` |
| --- | --- | --- |
| Chapter pages, from their date | built, with `noindex`, reachable only by their link | built and indexed |
| Menu, home page, `/stories/`, sitemap | nothing | listed |
| RSS feed (English) | nothing | the English version |

The series pages never list stories. The section titles are next to the switch.

## Fonts

The fonts in `blog/public/fonts/` are Latin subsets without most Vietnamese letters. `blog/src/assets/fonts/*-vi.woff2`
add them, from the full fonts in `brand/fonts/`. Only story pages use them, and they are on the site only when a story
is. To make one again:

```bash
uv run --with fonttools --with brotli pyftsubset brand/fonts/Inter.ttf --unicodes=U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+1EA0-1EF9,U+20AB --layout-features='*' --flavor=woff2 --output-file=blog/src/assets/fonts/Inter-vi.woff2
```

The character range is also in `blog/src/components/StoryFonts.astro`. The two faces of a family must have the same
`font-weight` range, or the browser ignores one of them; the component reads it from `global.css`.

## Checking

`blog/scripts/check-dist.mjs` checks the real chapters on every build. `npm run check:stories` in `blog/` (after
`prebuild.py` and `npm ci`; `blog.yml` runs it on pull requests) builds temporary copies of the blog with the synthetic chapters of `tests/fixtures/stories/`,
with the switch off and on. Sample chapters never go into the public content folder.
