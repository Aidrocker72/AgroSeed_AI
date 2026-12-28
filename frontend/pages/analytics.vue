<template>
  <div class="page-head">
    <div><h1>Аналитика цен</h1><p>История предложений вашей компании по одному сорту.</p></div>
    <NuxtLink class="btn secondary" to="/offers"><FileSpreadsheet />К прайсам</NuxtLink>
  </div>
  <p v-if="busy">Загрузка предложений…</p>
  <p v-else-if="failed" role="alert">Не удалось загрузить прайсы. <button class="btn secondary" @click="load">Повторить</button></p>
  <FieldEmpty v-else-if="!items.length" title="Добавьте первый прайс" text="После загрузки вы увидите цену за килограмм и её изменение по датам предложений.">
    <NuxtLink class="btn" to="/offers">Перейти к прайсам <ArrowRight /></NuxtLink>
  </FieldEmpty>
  <template v-else>
    <div class="filters">
      <label>Культура и сорт
        <select v-model="product" @change="supplier = ''">
          <option v-for="name in products" :key="name">{{ name }}</option>
        </select>
      </label>
      <label>Поставщик
        <select v-model="supplier">
          <option value="">Все поставщики</option>
          <option v-for="name in suppliers" :key="name">{{ name }}</option>
        </select>
      </label>
    </div>
    <MetricStrip :metrics="metrics" />
    <div class="stack">
      <section class="card">
        <div class="table-top">
          <h2>Минимальная цена за кг</h2>
          <span class="tag">{{ displayDate(first.date) }}<template v-if="days.length > 1"> — {{ displayDate(last.date) }}</template></span>
        </div>
        <div class="chart">
          <ClientOnly><LineChart :data="chartData" :options="options" /></ClientOnly>
        </div>
        <p>{{ days.length === 1 ? 'Для сравнения во времени добавьте предложение за другую дату.' : 'Точки показывают минимальную цену за каждый день с предложениями. Интервалы без прайсов соединены линией.' }}</p>
      </section>
      <section class="card">
        <h2>Лучшие предложения по датам</h2>
        <div class="records">
          <div v-for="day in [...days].reverse()" :key="day.date" class="record">
            <time :datetime="day.date">{{ displayDate(day.date) }}</time>
            <b>{{ day.supplier }}</b>
            <span>{{ day.weight }} кг</span>
            <strong>{{ rub.format(day.price) }}/кг</strong>
          </div>
        </div>
      </section>
    </div>
  </template>
</template>

<script setup lang="ts">
import { FileSpreadsheet, ArrowRight, Tags, CalendarRange, ChartSpline } from '@lucide/vue'
import type { Offer } from '~/types/offer'
definePageMeta({ middleware:'auth' })
const api = useApi()
const items = ref<Offer[]>([])
const busy = ref(true)
const failed = ref(false)
const product = ref('')
const supplier = ref('')
const rub = new Intl.NumberFormat('ru-RU', { style:'currency', currency:'RUB' })
const format = new Intl.DateTimeFormat('ru-RU', { timeZone:'UTC' })
const displayDate = (date:string) => format.format(Date.parse(date))
async function load() {
  failed.value = false
  busy.value = true
  try {
    items.value = await api<Offer[]>('/offers')
    product.value = items.value[0]?.product || ''
  } catch {
    failed.value = true
  } finally { busy.value = false }
}
onMounted(load)
const products = computed(() => [...new Set(items.value.map(item => item.product))].sort())
const offers = computed(() => items.value.filter(item => item.product === product.value))
const suppliers = computed(() => [...new Set(offers.value.map(item => item.supplier))].sort())
const days = computed(() => {
  const best = new Map<string,{date:string;price:number;supplier:string;weight:number}>()
  for (const row of offers.value) {
    if (supplier.value && row.supplier !== supplier.value) continue
    const price = Number(row.price_rub) / Number(row.weight_kg)
    if (price < (best.get(row.offered_on)?.price ?? Infinity)) {
      best.set(row.offered_on, { date:row.offered_on, price, supplier:row.supplier, weight:Number(row.weight_kg) })
    }
  }
  return [...best.values()].sort((a,b) => a.date.localeCompare(b.date))
})
const first = computed(() => days.value[0])
const last = computed(() => days.value[days.value.length-1])
const metrics = computed(() => [
  { icon:Tags, label:'На последнюю дату, ₽/кг', value:last.value.price.toLocaleString('ru-RU',{maximumFractionDigits:2}) },
  { icon:ChartSpline, label:'Изменение', value:days.value.length < 2 ? '—' :
    (last.value.price / first.value.price - 1).toLocaleString('ru-RU', { style:'percent', signDisplay:'exceptZero', maximumFractionDigits:1 }) },
  { icon:CalendarRange, label:'Дней с ценами', value:days.value.length },
])
const chartData = computed(() => ({
  datasets: [{
    label:'Цена за кг',
    data:days.value.map(day => ({ x:Date.parse(day.date), y:day.price })),
    borderColor:'#26744d', borderWidth:2.5, pointRadius:days.value.length > 45 ? 2 : 4,
    pointBackgroundColor:'#26744d', pointHoverRadius:6, pointBorderColor:'white', pointBorderWidth:1,
    fill:true, backgroundColor:'#86c66721',
  }],
}))
const options = computed(() => {
  const dates = days.value.map(day => Date.parse(day.date))
  const start = dates[0]
  const end = dates[dates.length - 1]
  const padding = start === end ? 86400000 : (end - start) * 0.035
  return {
    animation:false as const,
    maintainAspectRatio:false,
    interaction:{ intersect:false, mode:'nearest' as const, axis:'x' as const },
    plugins:{
      legend:{ display:false },
      tooltip:{ callbacks:{
        title:(data:any[]) => format.format(data[0].parsed.x),
        label:(ctx:any) => days.value[ctx.dataIndex].supplier + ' · ' + rub.format(ctx.parsed.y) + '/кг',
      } },
    },
    scales:{
      x:{ type:'linear' as const, grid:{ display:false }, min:start - padding, max:end + padding,
        afterBuildTicks:(scale:any) => {
          // Keep dates at their actual distances and leave room for both endpoint labels.
          const gap = (end - start) / Math.max(1, Math.floor((scale.chart.width - 75) / 90))
          const ticks = [start]
          for (const date of dates.slice(1, -1)) {
            if (date - ticks[ticks.length - 1] >= gap && end - date >= gap) ticks.push(date)
          }
          if (start !== end) ticks.push(end)
          scale.ticks = ticks.map(value => ({ value }))
        },
        ticks:{ autoSkip:false, maxRotation:0, callback:(value:number|string) => format.format(Number(value)) } },
      y:{ grace:'10%', grid:{ color:'#e8ede7' }, ticks:{ maxTicksLimit:6, callback:(value:number|string) => Number(value).toLocaleString('ru-RU') + ' ₽' } },
    },
  }
})
</script>

<style scoped>
.filters { display:flex; gap:16px; margin-bottom:22px }
label { flex:1; max-width:320px }
.chart { overflow:hidden; position:relative; height:clamp(225px,31vh,350px); margin-bottom:16px }
.card p { font-size:13px }
.records { max-height:350px; overflow:auto; margin-top:14px }
.record { display:grid; grid-template-columns:1fr 2fr 1fr 1fr; gap:12px; border-top:1px solid var(--line); padding:14px 0; font-size:14px; align-items:center; overflow-wrap:anywhere }
.record strong { text-align:right }
.record time,.record span { color:var(--muted) }
@media(max-width:640px) {
  .filters { display:grid; gap:12px; grid-template-columns:minmax(0,1fr) }
  label { max-width:none }
  .record { grid-template-columns:1fr 1fr; gap:6px }
  .record b { text-align:right }
}
</style>
