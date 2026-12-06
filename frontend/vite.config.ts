import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  publicDir: '../data/sample',
  envDir: '..',
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          charts: ['recharts'],
          'map-vendor': ['d3-geo', 'topojson-client'],
          icons: ['lucide-react'],
        },
      },
    },
  },
});
