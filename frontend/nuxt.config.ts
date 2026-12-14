import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'

const resolvePath = (path: string) => fileURLToPath(new URL(path, import.meta.url))

export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },
  srcDir: 'src/',
  serverDir: 'server/',
  dir: {
    layouts: 'app/layouts',
    middleware: 'app/middleware',
    pages: 'app/routes',
    plugins: 'app/plugins',
  },
  alias: {
    '@app': resolvePath('./src/app'),
    '@pages': resolvePath('./src/pages'),
    '@widgets': resolvePath('./src/widgets'),
    '@features': resolvePath('./src/features'),
    '@entities': resolvePath('./src/entities'),
    '@shared': resolvePath('./src/shared'),
  },
  components: false,
  modules: ['@nuxt/eslint', 'motion-v/nuxt'],
  css: ['@app/styles/main.css'],
  vite: {
    plugins: [tailwindcss()],
  },
  runtimeConfig: {
    backendBaseUrl: 'http://127.0.0.1:8000',
    public: {
      apiBase: '/api/v1',
    },
  },
  app: {
    head: {
      title: 'Bees in Kube — Песочницы Kubernetes',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1, viewport-fit=cover' },
        { name: 'theme-color', content: '#f4f6fa' },
      ],
    },
  },
})
