import site from '../data/site.json';

export const data: any = site as any;
export const items: any[] = data.items;
export const weeks: any[] = data.weeks;
export const combined: any = data.combined;
export const accounts: any = data.accounts;
export const addons: any[] = data.external?.addons ?? [];
export const calendar: any[] = data.calendar;
export const languages: Record<string, number> = data.languages;
export const openItems: any[] = data.open_items ?? [];

export const allRepos: any[] = [...accounts.main.repos, ...accounts.bot.repos];

/** Repositories that describe the site itself, not the work. */
export const META_REPOS = new Set(['indpriyanshuraj', 'indpriyanshuraj.github.io', 'indpriyanshuraj-bot']);

const NOISE = [
  /vibe.?cod/i,
  /not recommend/i,
  /don'?t use in production/i,
  /not for production/i,
  /may have many bugs/i,
  /made (?:by|with) (?:sarvam )?ai/i,
  /using (?:sarvam )?ai/i,
  /experimental project/i,
];

/**
 * Repository descriptions are written by hand and sometimes carry caveats
 * ("vibe coded", "don't use in production"). Show the factual part only.
 */
export function cleanDescription(text: string | null | undefined, fallback = ''): string {
  if (!text) return fallback;
  const sentences = String(text)
    .replace(/\s+/g, ' ')
    .split(/(?<=[.!?])\s+/)
    .filter((sentence) => !NOISE.some((pattern) => pattern.test(sentence)));
  const kept = sentences.join(' ').trim();
  return kept || fallback;
}

export const LANG_COLORS: Record<string, string> = {
  'C++': '#f34b7d',
  C: '#555555',
  Java: '#b07219',
  Rust: '#dea584',
  Python: '#3572a5',
  TypeScript: '#3178c6',
  JavaScript: '#f1e05a',
  Shell: '#89e051',
  HTML: '#e34c26',
  Astro: '#ff5a03',
  Kotlin: '#a97bff',
  CMake: '#da3434',
  GLSL: '#5686a5',
};

export function langColor(language: string | null | undefined): string {
  return LANG_COLORS[language ?? ''] ?? '#8b95a3';
}

export function repoUrl(full: string) {
  return `https://github.com/${full}`;
}

export function fmtDay(day: string) {
  const d = new Date(day + 'T00:00:00Z');
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', timeZone: 'UTC' });
}

export function fmtDayLong(day: string) {
  const d = new Date(day + 'T00:00:00Z');
  return d.toLocaleDateString('en-GB', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric', timeZone: 'UTC' });
}

export function weekRange(week: any) {
  if (!week) return '';
  return `${fmtDay(week.start)} – ${fmtDay(week.end)}`;
}

export function groupedByWeek(list: any[] = items) {
  const map = new Map<string, any[]>();
  for (const item of list) {
    if (!map.has(item.week)) map.set(item.week, []);
    map.get(item.week)!.push(item);
  }
  const weekMeta = new Map(weeks.map((w: any) => [w.week, w]));
  return [...map.entries()]
    .sort((a, b) => (a[0] < b[0] ? 1 : -1))
    .map(([week, rows]) => ({
      week,
      meta: weekMeta.get(week),
      rows: rows.sort((a, b) => (a.date < b.date ? 1 : -1)),
    }));
}

export const typeLabel: Record<string, string> = {
  commit: 'commit',
  pr: 'pull request',
  issue: 'issue',
  review: 'review',
  release: 'release',
};

export function uniqueRepos(list: any[] = items) {
  return [...new Set(list.map((i) => i.repo).filter(Boolean))].sort((a: string, b: string) => a.localeCompare(b));
}

export function heatmapColumns() {
  const byDay = new Map(calendar.map((d: any) => [d.date, d]));
  if (!calendar.length) return [];
  const first = new Date(calendar[0].date + 'T00:00:00Z');
  const last = new Date(calendar[calendar.length - 1].date + 'T00:00:00Z');
  const start = new Date(first);
  start.setUTCDate(start.getUTCDate() - start.getUTCDay());
  const cols: any[][] = [];
  const cursor = new Date(start);
  while (cursor <= last) {
    const col: any[] = [];
    for (let i = 0; i < 7; i++) {
      const key = cursor.toISOString().slice(0, 10);
      const entry = byDay.get(key);
      col.push({ date: key, total: entry?.total ?? 0, future: cursor > last });
      cursor.setUTCDate(cursor.getUTCDate() + 1);
    }
    cols.push(col);
  }
  return cols;
}

export function level(n: number) {
  if (!n) return '';
  if (n <= 2) return 'l1';
  if (n <= 5) return 'l2';
  if (n <= 9) return 'l3';
  return 'l4';
}
