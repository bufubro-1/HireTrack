import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
export default defineConfig({
  plugins: [react(), tailwindcss()],
  test: {
    environment: 'jsdom',
    clearMocks: true,
    // Bound concurrent jsdom workers on memory-constrained development runners.
    maxWorkers: 2,
  },
});
