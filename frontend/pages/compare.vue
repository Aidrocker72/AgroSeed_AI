<template>
  <div class="compare-page stack">
    <h1>Сравнение культур</h1>

    <div class="card controls stack">
      <div class="controls-row">
        <div class="form-group">
          <label>Регион</label>
          <select v-model="selectedTerritory">
            <option value="">Выберите регион</option>
            <option v-for="t in territories" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>
        </div>

        <div class="form-group">
          <label>Период прогноза</label>
          <div class="period-buttons">
            <button
              v-for="p in periods"
              :key="p.value"
              type="button"
              class="period-btn"
              :class="{ active: selectedPeriod === p.value }"
              @click="selectedPeriod = p.value"
            >{{ p.label }}</button>
          </div>
        </div>
      </div>

      <div class="form-group">
        <label>Культуры</label>
        <div class="crop-checks">
          <label v-for="crop in crops" :key="crop.name" class="crop-check">
            <input type="checkbox" v-model="selectedCrops" :value="crop.name" />
            <span class="crop-dot" :style="{ background: crop.color }"></span>
            {{ crop.name }}
          </label>
        </div>
      </div>

      <div class="controls-bottom">
        <button
          class="btn-compare"
          :disabled="auth.user?.active === false || isRunning || !selectedTerritory || !selectedCrops.length"
          @click="runComparison"
        >
          {{ isRunning ? `Анализ ${progressLabel}` : 'Сравнить' }}
        </button>
        <div v-if="isRunning" class="progress-bar">
          <div class="progress-fill" :style="{ width: progressPct + '%' }"></div>
        </div>
      </div>

      <div v-if="errorMsg" class="error-msg">{{ errorMsg }}</div>
    </div>

    <template v-if="results.length">
      <div class="card">
        <div class="chart-header">
          <h2>Динамика прогноза (₽)</h2>
          <div class="legend">
            <span v-for="r in results" :key="r.crop" class="legend-item">
              <span class="legend-dot" :style="{ background: colorOf(r.crop) }"></span>
              {{ r.crop }}
            </span>
          </div>
        </div>
        <div class="chart-wrap">
          <LineChart v-if="chartData" :data="chartData" :options="chartOptions" />
        </div>
      </div>

      <div class="card">
        <div class="table-top">
          <h2>Итоговая сводка</h2>
          <button class="export-btn" @click="exportCsv">Скачать CSV</button>
        </div>
        <table class="summary-table">
          <thead>
            <tr>
              <th>Культура</th>
              <th>Последняя цена</th>
              <th>Прогноз</th>
              <th>Изменение</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in results" :key="r.crop">
              <td>
                <span class="legend-dot" :style="{ background: colorOf(r.crop) }"></span>
                {{ r.crop }}
              </td>
              <td>{{ formatPrice(r.lastKnownPrice) }}</td>
              <td>{{ formatPrice(r.lastForecastPrice) }}</td>
              <td :class="r.change >= 0 ? 'positive' : 'negative'">
                {{ r.change >= 0 ? '+' : '' }}{{ r.change.toFixed(1) }}%
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ middleware: 'auth' })

const auth = useAuthStore()
const forecastStore = useForecastStore()
const { territories } = storeToRefs(forecastStore)

const crops = [
  { name: 'Пшеница',     color: '#f59e0b' },
  { name: 'Кукуруза',    color: '#f97316' },
  { name: 'Соя',         color: '#22c55e' },
  { name: 'Подсолнечник',color: '#8b5cf6' },
  { name: 'Ячмень',      color: '#3b82f6' },
]

const periods = [
  { label: '7 дней',  value: 7  },
  { label: '14 дней', value: 14 },
  { label: '30 дней', value: 30 },
  { label: '90 дней', value: 90 },
]

const selectedTerritory = ref('')
const selectedCrops = ref<string[]>(['Пшеница', 'Кукуруза', 'Соя'])
const selectedPeriod = ref(30)

const isRunning = ref(false)
const progressStep = ref(0)
const progressTotal = ref(0)
const errorMsg = ref('')

interface CropResult {
  crop: string
  forecast: { date: string; predicted_price: number }[]
  lastKnownPrice: number
  lastForecastPrice: number
  change: number
}
const results = ref<CropResult[]>([])

const progressPct = computed(() =>
  progressTotal.value ? Math.round((progressStep.value / progressTotal.value) * 100) : 0
)
const progressLabel = computed(() =>
  progressTotal.value ? `${progressStep.value}/${progressTotal.value}` : ''
)

onMounted(async () => {
  if (!territories.value.length) await forecastStore.fetchTerritories()
})

const colorOf = (cropName: string) =>
  crops.find(c => c.name === cropName)?.color ?? '#999'

const runComparison = async () => {
  if (!selectedTerritory.value || !selectedCrops.value.length) return

  isRunning.value = true
  errorMsg.value = ''
  results.value = []
  progressStep.value = 0
  progressTotal.value = selectedCrops.value.length

  const collected: CropResult[] = []

  for (const cropName of selectedCrops.value) {
    try {
      const data = await forecastStore.runForecastForCrop(
        Number(selectedTerritory.value),
        cropName,
        selectedPeriod.value,
      )
      const forecast = data.ai_result?.forecast ?? []
      const lastKnownPrice = data.ai_result?.model_info?.last_known_price ?? 0
      const lastForecastPrice = forecast[forecast.length - 1]?.predicted_price ?? 0
      const change = lastKnownPrice
        ? ((lastForecastPrice - lastKnownPrice) / lastKnownPrice) * 100
        : 0
      collected.push({ crop: cropName, forecast, lastKnownPrice, lastForecastPrice, change })
    } catch (e: any) {
      errorMsg.value = `Ошибка по культуре "${cropName}": ${e.data?.detail || e.message}`
    }
    progressStep.value++
  }

  results.value = collected
  isRunning.value = false
}

const chartData = computed(() => {
  if (!results.value.length) return null

  const labels = results.value[0].forecast.map((f: any) => f.date)

  return {
    labels,
    datasets: results.value.map(r => ({
      label: r.crop,
      data: r.forecast.map((f: any) => f.predicted_price),
      borderColor: colorOf(r.crop),
      backgroundColor: colorOf(r.crop) + '18',
      tension: 0.4,
      pointRadius: 1,
      fill: false,
    })),
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        label: (ctx: any) =>
          `${ctx.dataset.label}: ${new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB', minimumFractionDigits: 0 }).format(ctx.parsed.y)}`,
      },
    },
  },
  scales: { y: { beginAtZero: false } },
}

const formatPrice = (price: number) =>
  price
    ? new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB', minimumFractionDigits: 0 }).format(price)
    : '—'

const exportCsv = () => {
  if (!results.value.length) return

  const territory = territories.value.find((t: any) => t.id === Number(selectedTerritory.value))?.name ?? ''
  const dates = results.value[0].forecast.map((f: any) => f.date)

  const cropNames = results.value.map(r => r.crop)
  const header = ['Дата (демоданные)', ...cropNames]
  const rows = dates.map((date, i) => [
    date,
    ...results.value.map(r => r.forecast[i]?.predicted_price ?? ''),
  ])

  const csv = [header, ...rows].map(r => r.join(';')).join('\n')
  const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `agroseed_demo_compare_${territory}_${selectedPeriod.value}d.csv`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.controls-row { display:flex; flex-wrap:wrap; gap:20px; align-items:end }
.form-group { min-width:0 }
.controls-row .form-group:first-child { flex:1; min-width:min(100%,240px) }
.crop-checks .crop-check { margin:0 }
.progress-bar { background:var(--soft); border-radius:12px; height:8px; width:180px; overflow:hidden }
.progress-fill { height:100%; background:var(--green) }
.card { overflow:auto }
.summary-table { border-collapse:collapse; width:100%; font-size:14px; white-space:nowrap }
th,td { text-align:right; padding:15px 10px; border-top:1px solid var(--line) }
th { color:var(--muted) }
th:first-child,td:first-child { text-align:left }
</style>
