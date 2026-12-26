// When dated content goes live. Plain JavaScript so that astro.config.mjs and scripts/check-dist.mjs
// share the rule with the pages (src/lib.ts).

/** Today's date in Asia/Ho_Chi_Minh, as YYYY-MM-DD. */
export const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Ho_Chi_Minh' }).format(new Date());

/**
 * A day (YYYY-MM-DD) is live on or after itself; SHOW_FUTURE=1 makes every day live.
 * @param {string} day
 */
export const isLiveDay = (day) => process.env.SHOW_FUTURE === '1' || day <= today();

/**
 * The day of a note id. Note ids are post folder names, `<YYYY-MM-DD>-<slug>` (tools/validate.py checks that).
 * @param {string} id
 * @returns {string | undefined}
 */
export const noteDay = (id) => id.match(/^(\d{4}-\d{2}-\d{2})-/)?.[1];

/**
 * Sitemap filter: drop the page of a note whose day has not come. Its page is built early, so a scheduled
 * link to it works, but it stays out of every listing until its day (the site is rebuilt daily).
 * @param {string} page absolute page URL
 */
export const notFutureNote = (page) => {
  const id = new URL(page).pathname.match(/\/notes\/([^/]+)\/$/)?.[1];
  const day = id && noteDay(id);
  return !day || isLiveDay(day);
};

/**
 * Whether a page belongs to the stories section (docs/stories.md).
 * @param {string} page absolute page URL
 * @param {string} base base path of the site, as in astro.config.mjs
 */
export const isStoryPage = (page, base) => new URL(page).pathname.startsWith(`${base.replace(/\/$/, '')}/stories/`);
