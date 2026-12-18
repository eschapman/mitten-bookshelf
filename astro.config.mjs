import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Swap in the real domain once it's registered.
export default defineConfig({
  site: 'https://mittenbookshelf.com',
  integrations: [sitemap()],
  trailingSlash: 'ignore',
});
