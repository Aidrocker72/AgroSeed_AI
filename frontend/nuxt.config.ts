import { defineNuxtConfig } from 'nuxt/config'

export default defineNuxtConfig({
  routeRules: { '/admin': { ssr: false }, '/admin/**': { ssr: false } },
  css: ['@fontsource-variable/manrope', '~/assets/base.css'],
  app: {
    head: {
      htmlAttrs: { lang: 'ru' },
      title: 'AgroSeed AI',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { hid: 'description', name: 'description', content: 'Сравнение предложений поставщиков семян' }
      ],
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: '/mark.svg' }
      ]
    }
  },

  // Модули
  modules: [
    '@pinia/nuxt'
  ],

  // Конфигурация runtime
  runtimeConfig: {
    public: {
      apiBaseUrl: process.env.API_BASE_URL || 'http://localhost:8000/api/v1'
    }
  },

  // Плагины
  plugins: [
    '~/plugins/chart.client.ts'
  ],

  // Настройки сборки
  build: {
    transpile: ['chart.js']
  },

  // Настройки devtools
  devtools: { enabled: false }
})
