<template>
  <div class="forecast-detail">
    <div v-if="loading" class="loading">Загрузка...</div>

    <div v-else-if="currentForecast" class="forecast-content stack">
      <div class="forecast-header">
        <NuxtLink to="/dashboard" class="back-link">← Назад</NuxtLink>
        <h1>{{ getTerritoryName(currentForecast.territory_id) }}</h1>
        <div class="header-tags">
          <span class="tag tag-crop">{{ currentForecast.raw_data?.crop_name || 'Культура не указана' }}</span>
          <span class="tag tag-period">{{ currentForecast.raw_data?.forecast_period || 30 }} дней</span>
          <span class="tag tag-date">{{ formatDate(currentForecast.created_at) }}</span>
        </div>
      </div>

      <div class="two-col">
        <!-- График -->
        <div class="card chart-card">
          <h2>График прогноза цен</h2>
          <div class="chart-wrap">
            <LineChart
              v-if="chartData"
              :data="chartData"
              :options="chartOptions"
            />
          </div>
        </div>

        <!-- Сводка -->
        <div class="sidebar">
          <div class="card stat-card">
            <div class="stat-label">Последняя цена</div>
            <div class="stat-value">{{ formatPrice(currentForecast.ai_result?.model_info?.last_known_price) }}</div>
            <div class="stat-sub">{{ currentForecast.ai_result?.model_info?.last_known_date }}</div>
          </div>
          <div class="card stat-card">
            <div class="stat-label">Прогноз на {{ currentForecast.raw_data?.forecast_period || 30 }} дней</div>
            <div class="stat-value">{{ formatPrice(lastForecastPrice) }}</div>
            <div class="stat-sub" :class="trendClass">{{ trendLabel }}</div>
          </div>
          <div class="card stat-card">
            <div class="stat-label">Модель</div>
            <div class="stat-value model-name">{{ currentForecast.ai_result?.model_info?.model_type || 'Нет данных' }}</div>
          </div>
        </div>
      </div>

      <!-- Таблица -->
      <div class="card">
        <div class="table-top">
          <h2>Прогнозируемые данные</h2>
          <button class="export-btn" @click="exportCsv">Скачать CSV</button>
        </div>
        <div class="data-table">
          <div class="table-header">
            <div>Дата</div>
            <div>Цена (₽)</div>
            <div>Изменение</div>
          </div>
          <div
            v-for="(item, index) in currentForecast.ai_result.forecast"
            :key="index"
            class="table-row"
          >
            <div>{{ formatDate(item.date) }}</div>
            <div class="col-price">{{ formatPrice(item.predicted_price) }}</div>
            <div :class="getChangeClass(item, index)">{{ getChangeValue(item, index) }}</div>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="error">Прогноз не найден</div>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

const route = useRoute()
const forecastStore = useForecastStore()
const { currentForecast, loading, territories } = storeToRefs(forecastStore)

const forecastId = computed(() => parseInt(route.params.id as string))

onMounted(async () => {
  if (!territories.value.length) await forecastStore.fetchTerritories()
  await forecastStore.fetchForecastById(forecastId.value)
})

watch(forecastId, async (id: number) => {
  if (id) await forecastStore.fetchForecastById(id)
})

const chartData = computed(() => {
  if (!currentForecast.value) return null
  const forecast = currentForecast.value.ai_result.forecast
  const ci = currentForecast.value.ai_result.confidence_interval
  return {
    labels: forecast.map((item: any) => item.date),
    datasets: [
      {
        label: 'Прогноз',
        data: forecast.map((item: any) => item.predicted_price),
        borderColor: '#26744d',
        backgroundColor: 'rgba(42, 119, 71, 0.08)',
        tension: 0.4,
        fill: false,
        pointRadius: 2,
      },
      ...(ci ? [{
        label: 'Верхняя граница',
        data: ci.upper_bound,
        borderColor: 'rgba(42,119,71,0.25)',
        backgroundColor: 'rgba(42,119,71,0.08)',
        borderDash: [4, 4],
        tension: 0.4,
        fill: '+1',
        pointRadius: 0,
      }, {
        label: 'Нижняя граница',
        data: ci.lower_bound,
        borderColor: 'rgba(42,119,71,0.25)',
        backgroundColor: 'rgba(42,119,71,0.08)',
        borderDash: [4, 4],
        tension: 0.4,
        fill: false,
        pointRadius: 0,
      }] : []),
    ],
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: { y: { beginAtZero: false } },
}

const lastForecastPrice = computed(() => {
  const f = currentForecast.value?.ai_result?.forecast
  return f?.length ? f[f.length - 1].predicted_price : null
})

const trendClass = computed(() => {
  const last = lastForecastPrice.value
  const first = currentForecast.value?.ai_result?.model_info?.last_known_price
  if (!last || !first) return ''
  return last >= first ? 'positive' : 'negative'
})

const trendLabel = computed(() => {
  const last = lastForecastPrice.value
  const first = currentForecast.value?.ai_result?.model_info?.last_known_price
  if (!last || !first) return ''
  const pct = ((last - first) / first) * 100
  return `${pct >= 0 ? '+' : ''}${pct.toFixed(1)}% за период`
})

const getTerritoryName = (id: number) => {
  const t = territories.value.find((t: any) => t.id === id)
  return t ? t.name : `Территория ${id}`
}

const formatDate = (d: string) =>
  new Date(d).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })

const formatPrice = (price: number) =>
  price != null
    ? new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB', minimumFractionDigits: 0 }).format(price)
    : '—'

const getChangeValue = (item: any, index: number) => {
  if (index === 0) return '—'
  const prev = currentForecast.value?.ai_result.forecast[index - 1]
  if (!prev) return '—'
  const pct = ((item.predicted_price - prev.predicted_price) / prev.predicted_price) * 100
  return `${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%`
}

const getChangeClass = (item: any, index: number) => {
  if (index === 0) return ''
  const prev = currentForecast.value?.ai_result.forecast[index - 1]
  if (!prev) return ''
  return item.predicted_price >= prev.predicted_price ? 'positive' : 'negative'
}

const exportCsv = () => {
  const f = currentForecast.value
  if (!f) return

  const forecast = f.ai_result.forecast
  const ci = f.ai_result.confidence_interval
  const territory = getTerritoryName(f.territory_id)
  const crop = f.raw_data?.crop_name || ''
  const period = f.raw_data?.forecast_period || 30

  const header = ['Дата', 'Демопрогноз (₽)', 'Нижняя граница (₽)', 'Верхняя граница (₽)', 'Изменение (%)']
  const rows = forecast.map((item: any, i: number) => {
    const prev = forecast[i - 1]
    const pct = prev ? (((item.predicted_price - prev.predicted_price) / prev.predicted_price) * 100).toFixed(2) : ''
    const lower = ci?.lower_bound?.[i] ?? ''
    const upper = ci?.upper_bound?.[i] ?? ''
    return [item.date, item.predicted_price, lower, upper, pct]
  })

  const csv = [header, ...rows].map(r => r.join(';')).join('\n')
  const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `agroseed_demo_${territory}_${crop}_${period}d.csv`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.forecast-header h1 { margin:16px 0 }
.two-col { display:grid; gap:18px; grid-template-columns:minmax(0,1fr) minmax(220px,29%) }
.chart-wrap { margin-top:20px }
.sidebar { display:grid; gap:12px }
.stat-card { padding:18px }
.stat-label,.stat-sub { font-size:13px }
.stat-label { color:var(--muted) }
.stat-value { font-weight:750; font-size:22px; margin:4px 0; letter-spacing:-.03em }
.model-name { font-size:15px; overflow-wrap:anywhere }
.data-table { overflow:auto; max-height:560px }
.table-header,.table-row { display:grid; grid-template-columns:repeat(3,minmax(110px,1fr)); min-width:360px; text-align:right; padding:13px; border-bottom:1px solid var(--line); font-variant-numeric:tabular-nums; font-size:14px }
.table-header { background:var(--soft); position:sticky; top:0; font-weight:700 }
.table-header div:first-child,.table-row div:first-child { text-align:left }
@media(max-width:800px) { .two-col { grid-template-columns:minmax(0,1fr) } }
</style>
