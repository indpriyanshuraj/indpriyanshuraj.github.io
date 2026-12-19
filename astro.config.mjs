// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://indpriyanshuraj.github.io',
  output: 'static',
  integrations: [sitemap()],
  trailingSlash: 'ignore',
  build: { format: 'directory' },
});
