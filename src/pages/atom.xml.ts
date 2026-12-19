import type { APIRoute } from 'astro';
import { items, data, accounts } from '../lib/data';

const BASE = 'https://indpriyanshuraj.github.io';

function esc(value: string) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export const GET: APIRoute = () => {
  const entries = items.slice(0, 60);
  const updated = entries[0]?.date ?? data.generated_at;

  const body = `<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Priyanshu Raj — contributions</title>
  <subtitle>Commits, pull requests, reviews, issues and addon releases across ${esc(accounts.main.login)} and ${esc(accounts.bot.login)}</subtitle>
  <link href="${BASE}/atom.xml" rel="self" type="application/atom+xml" />
  <link href="${BASE}/" rel="alternate" type="text/html" />
  <id>${BASE}/</id>
  <updated>${updated}</updated>
  <author>
    <name>Priyanshu Raj</name>
    <uri>${BASE}/</uri>
  </author>
  <rights>Public GitHub activity, collected weekly.</rights>
  <generator uri="${BASE}/">indpriyanshuraj.github.io</generator>
${entries
  .map(
    (item: any) => `  <entry>
    <title>${esc(`${item.title} — ${item.repo ?? ''}`)}</title>
    <link href="${esc(item.url ?? BASE)}" rel="alternate" type="text/html" />
    <id>tag:github.com,2026:${esc(item.id)}</id>
    <updated>${item.date}</updated>
    <published>${item.date}</published>
    <category term="${esc(item.type)}" />
    <category term="${esc(item.source)}" />
    <summary type="text">${esc(`${item.type} in ${item.repo ?? 'addons'}${item.meta ? ` (${item.meta})` : ''} by ${item.account}`)}</summary>
  </entry>`
  )
  .join('\n')}
</feed>
`;

  return new Response(body, {
    headers: { 'Content-Type': 'application/atom+xml; charset=utf-8' },
  });
};
