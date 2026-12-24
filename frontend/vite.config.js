import { defineConfig } from 'vite';
import preact from '@preact/preset-vite';

export default defineConfig({
  plugins: [preact()],
  // Relative asset URLs, so the app also works when served under a sub-path.
  base: './',
  server: {
    // The API is proxied in dev, so the browser only ever talks to one origin.
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
});
