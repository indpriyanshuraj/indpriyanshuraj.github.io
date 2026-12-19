import { readFileSync } from 'node:fs';

export interface SocialLink {
  name: string;
  url: string;
  label: string;
  slug: string;
  icon: string;
}

const FILE = new URL('../../data/social.md', import.meta.url);

function slugify(name: string): string {
  return name
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
}

/**
 * Parse data/social.md. Each `## Name` block holds one markdown link and one
 * inline <svg> icon. Nothing else is required, so adding a link means editing
 * that file only.
 */
export function parseSocial(markdown: string): SocialLink[] {
  const blocks = markdown.split(/^##\s+/m).slice(1);
  const links: SocialLink[] = [];

  for (const block of blocks) {
    const lines = block.split('\n');
    const name = lines[0].trim();
    const body = lines.slice(1).join('\n');
    const link = body.match(/\[([^\]]+)\]\(([^)\s]+)\)/);
    const icon = body.match(/<svg[\s\S]*?<\/svg>/);
    if (!name || !link || !icon) continue;
    links.push({
      name,
      url: link[2],
      label: link[1],
      slug: slugify(name),
      icon: icon[0].replace(/\s+/g, ' ').trim(),
    });
  }

  return links;
}

export const social: SocialLink[] = parseSocial(readFileSync(FILE, 'utf8'));

export function socialBySlug(slug: string): SocialLink | undefined {
  return social.find((link) => link.slug === slug);
}
