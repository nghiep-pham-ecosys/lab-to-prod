// Everything a reader-facing page needs to know about the site. No secrets here.
export const SITE = {
  title: 'Nghiep Pham · Lab to Prod',
  short: 'Lab to Prod',
  tagline: 'AI engineering, ML and climate — notes from a chemist turned AI engineer',
  description:
    'Notes on AI engineering, machine learning and climate by Nghiep Pham, a chemist turned AI engineer. Short notes on weekdays, one long article every Saturday.',
  author: 'Nghiep Pham',
  github: 'https://github.com/pqnghiep1354',
  repo: 'https://github.com/nghiep-pham-ecosys/lab-to-prod',
  x: 'https://x.com/pqnghiep1354',
  linkedin: '', // full profile URL; the link is hidden while this is empty
  goatcounter: '', // GoatCounter site code, e.g. "labtoprod"; no script is loaded while empty
  searchConsole: '', // Google Search Console verification token
  timezone: 'Asia/Ho_Chi_Minh',
  // Long bilingual essays (docs/stories.md). listed is the one switch of the section: while it is false, a chapter
  // page exists from its date but nothing links to it (menu, home page, RSS, sitemap) and it has noindex.
  stories: { listed: false, title: { en: 'Stories', vi: 'Chuyện kể' } },
};
