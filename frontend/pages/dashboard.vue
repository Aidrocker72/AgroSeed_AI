<template>
  <div class="dashboard">
    <h1>Прогнозы</h1>

    <div class="dashboard-content">
      <div class="card">
        <h2>Новый прогноз</h2>
        <form @submit.prevent="createForecast">
          <div class="form-group">
            <label for="territory">Регион</label>
            <select v-model="selectedTerritory" id="territory" required>
              <option value="">Выберите регион</option>
              <option v-for="t in territories" :key="t.id" :value="t.id">
                {{ t.name }}
              </option>
            </select>
          </div>

          <div class="form-group">
            <label for="crop">Культура</label>
            <select v-model="selectedCrop" id="crop" required>
              <option v-for="c in crops" :key="c" :value="c">{{ c }}</option>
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
              >
                {{ p.label }}
              </button>
            </div>
          </div>

          <button type="submit" :disabled="loading || !selectedTerritory || auth.user?.active === false" class="btn btn-primary">
            {{ loading ? 'Создание...' : 'Создать прогноз' }}
          </button>
          <div v-if="error" class="error-message">{{ error }}</div>
        </form>
      </div>

      <div class="card">
        <h2>Мои прогнозы</h2>
        <div v-if="forecasts.length === 0" class="empty">
          <ChartSpline /><h3>Сохранённых прогнозов пока нет</h3><p>Выберите регион, культуру и период для первого расчёта.</p>
        </div>
        <div v-else class="forecasts-list">
          <div v-for="forecast in forecasts" :key="forecast.id" class="forecast-item">
            <div class="forecast-info">
              <h3>{{ getTerritoryName(forecast.territory_id) }}</h3>
              <div class="forecast-tags">
                <span class="tag tag-crop">{{ forecast.raw_data?.crop_name || '—' }}</span>
                <span class="tag tag-period">{{ forecast.raw_data?.forecast_period || 30 }} дней</span>
              </div>
              <p class="forecast-date">{{ formatDate(forecast.created_at) }}</p>
            </div>
            <div class="forecast-actions">
              <NuxtLink :to="`/forecast/${forecast.id}`" class="btn btn-secondary">
                Открыть
              </NuxtLink>
              <button v-if="!auth.user?.suspended" class="btn btn-danger" @click="handleDelete(forecast.id)">
                Удалить
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ChartSpline } from '@lucide/vue'
definePageMeta({
  middleware: 'auth'
})

const auth = useAuthStore()
const forecastStore = useForecastStore()
const { forecasts, territories, loading, error } = storeToRefs(forecastStore)

const crops = ['Пшеница', 'Кукуруза', 'Соя', 'Подсолнечник', 'Ячмень']
const periods = [
  { label: '7 дней', value: 7 },
  { label: '14 дней', value: 14 },
  { label: '30 дней', value: 30 },
  { label: '90 дней', value: 90 },
]

const selectedTerritory = ref('')
const selectedCrop = ref('Пшеница')
const selectedPeriod = ref(30)

onMounted(async () => {
  await forecastStore.fetchTerritories()
  await forecastStore.fetchForecasts()
})

const createForecast = async () => {
  if (!selectedTerritory.value) return
  try {
    const forecast = await forecastStore.createForecast(
      Number(selectedTerritory.value),
      selectedCrop.value,
      selectedPeriod.value
    )
    selectedTerritory.value = ''
    await navigateTo(`/forecast/${forecast.id}`)
  } catch (error) {
    console.error('Error creating forecast:', error)
  }
}

const handleDelete = async (id: number) => {
  if (!confirm('Удалить прогноз?')) return
  try {
    await forecastStore.deleteForecast(id)
  } catch (e) {
    console.error('Error deleting forecast:', e)
  }
}

const getTerritoryName = (territoryId: number) => {
  const t = territories.value.find((t: { id: number; name: string }) => t.id === territoryId)
  return t ? t.name : 'Неизвестный регион'
}

const formatDate = (dateString: string) => {
  return new Date(dateString).toLocaleDateString('ru-RU', { year: 'numeric', month: 'short', day: 'numeric' })
}
</script>

<style scoped>
.dashboard-content { display:grid; grid-template-columns:minmax(305px,2fr) minmax(0,3fr); gap:20px; margin-top:24px; align-items:start }
form,.form-group { margin-top:22px }
.period-buttons { display:grid; grid-template-columns:repeat(2,1fr) }
.period-btn { justify-content:center }
.btn-primary { width:100%; margin-top:24px }
.forecasts-list { margin-top:16px; max-height:65vh; overflow:auto }
.forecast-item { display:flex; gap:12px; align-items:center; flex-wrap:wrap; padding:18px 0; border-top:1px solid var(--line); justify-content:space-between }
.forecast-tags { margin:10px 0 6px }
.forecast-date,.empty p { font-size:13px }
.empty p { margin:8px auto; max-width:295px }
.forecast-actions .btn { font-size:13px; min-height:36px; padding:8px 12px }
@media(max-width:770px) { .dashboard-content { grid-template-columns:minmax(0,1fr) } }
</style>
