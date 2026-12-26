// @ts-check
import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://indpriyanshuraj.github.io',
  output: 'static',
  trailingSlash: 'ignore',
  build: { format: 'directory' },
});
