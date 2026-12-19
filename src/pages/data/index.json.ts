import type { APIRoute } from 'astro';
import { items, data, combined, accounts } from '../../lib/data';

export const GET: APIRoute = () => {
  const payload = {
    generated_at: data.generated_at,
    window_days: data.window_days,
    site: 'https://indpriyanshuraj.github.io',
    accounts: {
      main: accounts.main.login,
      bot: accounts.bot.login,
    },
    totals: combined,
    items: items.map((item: any) => ({
      id: item.id,
      date: item.date,
      day: item.day,
      week: item.week,
      type: item.type,
      source: item.source,
      account: item.account,
      repo: item.repo,
      org: item.org,
      title: item.title,
      url: item.url,
      meta: item.meta,
    })),
  };

  return new Response(JSON.stringify(payload, null, 1), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
