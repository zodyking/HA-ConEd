import { defineConfig, type Plugin } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

/**
 * HA Companion on Android loads the add-on in a WebView iframe.
 * Vite's default type="module" scripts often never run there (white screen),
 * while desktop Chrome does. Emit one classic IIFE file and a defer <script>.
 */
function classicScripts(): Plugin {
  return {
    name: 'classic-scripts',
    apply: 'build',
    transformIndexHtml: {
      order: 'post',
      handler(html) {
        return html
          .replace(/<script type="module" crossorigin /g, '<script defer ')
          .replace(/<script type="module" /g, '<script defer ')
          .replace(/\s+crossorigin(?:=(?:"[^"]*"|'[^']*'|[^\s>]+))?/g, '')
      },
    },
  }
}

export default defineConfig({
  plugins: [vue(), classicScripts()],
  base: './',
  build: {
    target: ['es2015', 'chrome64', 'safari12'],
    modulePreload: false,
    rollupOptions: {
      output: {
        format: 'iife',
        inlineDynamicImports: true,
      },
    },
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
