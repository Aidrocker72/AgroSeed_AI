<template>
  <div class="page-head">
    <div><h1>Прайсы поставщиков</h1><p>Сравнивайте цены за килограмм и стоимость всей партии.</p></div>
    <div v-if="auth.user?.active !== false" class="actions">
      <button class="btn secondary" :disabled="busy || importing" :aria-expanded="panel === 'upload'" @click="toggle('upload')"><Upload />Импорт из файла</button>
      <button class="btn" :disabled="busy || importing" :aria-expanded="panel === 'manual'" @click="toggle('manual')"><Plus />Добавить цену</button>
    </div>
  </div>
  <MetricStrip :metrics="metrics" />
  <section v-if="panel && auth.user?.active !== false" class="editor">
    <button class="dismiss" aria-label="Закрыть форму" :disabled="busy || importing" @click="panel = null"><X /></button>
    <OfferImport v-if="panel === 'upload'" @saved="merge" @pending="importing = $event" />
    <form v-else class="card" @submit.prevent="add">
      <h2>Новое предложение</h2>
      <label>Культура и сорт
        <input v-model.trim="form.product" list="products" placeholder="Например, соя А" required maxlength="160" />
        <datalist id="products"><option v-for="name in products" :key="name" :value="name" /></datalist>
      </label>
      <label>Поставщик<input v-model.trim="form.supplier" required maxlength="120" placeholder="Название" /></label>
      <label>Дата цены<input v-model="form.offered_on" required type="date" /></label>
      <label>Вес упаковки, кг<input v-model="form.weight_kg" type="number" step="0.001" min="0.001" max="9999999.999" required placeholder="25" /></label>
      <label>Цена упаковки, ₽<input v-model="form.price_rub" type="number" step="0.01" min="0.01" max="9999999999.99" required placeholder="3500" /></label>
      <button class="btn" :disabled="busy">Сохранить</button>
    </form>
  </section>
  <p v-if="error" role="alert">{{ error }}</p>
  <div v-if="items.length" class="card price-list">
    <div class="filters">
      <label>Культура и сорт
        <select v-model="filter">
          <option value="">Все сорта по дате</option>
          <option v-for="name in products" :key="name" :value="name">{{ name }}</option>
        </select>
      </label>
      <label v-if="filter">Нужно закупить, кг
        <input v-model="quantity" type="number" step="0.001" min="0.001" max="9999999" placeholder="Например, 100" />
      </label>
      <label class="search">Поиск
        <span><Search /><input v-model="search" type="search" placeholder="Сорт или поставщик" /></span>
      </label>
    </div>
    <p v-if="filter && quantity !== '' && !grams" role="alert">Укажите от 0,001 до 9 999 999 кг с точностью до грамма.</p>
    <div v-if="grams && rows.length" class="estimate" role="status">
      <Calculator />
      <div>
        <strong>Минимальная сумма — {{ money.format(total(rows[0])) }} ₽ · {{ rows[0].supplier }}</strong>
        <p v-if="rows.length > 1">Разница с самым дорогим предложением — {{ money.format(total(rows[rows.length - 1]) - total(rows[0])) }} ₽</p>
        <small>Целые упаковки у одного поставщика. Включены все даты, проверьте актуальность цен.</small>
      </div>
    </div>
    <div v-if="rows.length" class="sheet">
      <table>
        <thead><tr><th>Дата</th><th>Сорт</th><th>Поставщик</th><th>Вес, кг</th><th>Упаковка, ₽</th><th>₽ / кг <ArrowDown v-if="filter && !grams" /></th><template v-if="grams"><th>Упаковок</th><th>Итого, ₽ <ArrowDown /></th></template><th></th></tr></thead>
        <tbody>
          <tr v-for="row in rows" :key="row.id" :class="{ best: grams && total(row) === total(rows[0]) }">
            <td>{{ row.offered_on.split('-').reverse().join('.') }}</td>
            <td><span class="tag">{{ row.product }}</span></td><td>{{ row.supplier }}</td>
            <td data-label="Вес, кг">{{ Number(row.weight_kg).toLocaleString('ru-RU') }}</td>
            <td data-label="Упаковка, ₽">{{ money.format(Number(row.price_rub)) }}</td>
            <td data-label="₽ / кг"><strong>{{ money.format(unitPrice(row)) }}</strong></td>
            <template v-if="grams"><td data-label="Упаковок">{{ packs(row) }}</td><td data-label="Итого, ₽"><strong>{{ money.format(total(row)) }}</strong></td></template>
            <td><button v-if="!auth.user?.suspended" class="remove" title="Удалить" :aria-label="'Удалить предложение ' + row.supplier" :disabled="busy || importing" @click="remove(row)"><Trash2 /></button></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">Ничего не найдено. Измените запрос или выберите другой сорт.</p>
    <p class="hint"><Info />{{ filter ? 'Сравнивайте предложения с одинаковыми условиями доставки и НДС.' : 'Выберите сорт, чтобы рассчитать закупку целыми упаковками.' }}</p>
  </div>
  <FieldEmpty v-else-if="!busy && !error && !panel" title="Пока нет предложений"
    text="Добавьте цену вручную или загрузите прайс из Excel или CSV. Поставщики и сорта появятся здесь после сохранения.">
    <a class="btn secondary" href="/offers-template.csv" download><Download />Скачать шаблон CSV</a>
  </FieldEmpty>
  <p v-else-if="busy" role="status">Загрузка…</p>
</template>

<script setup lang="ts">
import { Plus, Upload, Calculator, X, Search, ArrowDown, Trash2, Info, Download, FileSpreadsheet, Warehouse, Sprout } from '@lucide/vue'
import type { Offer } from '~/types/offer'
definePageMeta({ middleware: 'auth' })
const panel = ref<'upload' | 'manual' | null>(null)
const search = ref('')
function toggle(mode: 'upload' | 'manual') {
  panel.value = panel.value === mode ? null : mode
  error.value = ''
}
const importing = ref(false)
const quantity = ref<number | ''>('')
const auth = useAuthStore()
const api = useApi()
const items = ref<Offer[]>([])
const filter = ref('')
const error = ref('')
const busy = ref(true)
const form = reactive({ product: '', supplier: '', offered_on: '', price_rub: '', weight_kg: '' })
const money = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const products = computed(() => [...new Set(items.value.map(item => item.product))].sort())
const metrics = computed(() => [
  { icon:FileSpreadsheet, label:'Предложений', value:items.value.length },
  { icon:Warehouse, label:'Поставщиков', value:new Set(items.value.map(item => item.supplier)).size },
  { icon:Sprout, label:'Сортов', value:products.value.length },
])
const unitPrice = (item: Offer) => Number(item.price_rub) / Number(item.weight_kg)
// Calculate in grams to avoid an extra pack when a decimal ratio is exact.
const grams = computed(() => {
  const kg = Number(quantity.value)
  return filter.value && kg >= 0.001 && kg <= 9999999 && Number(kg.toFixed(3)) === kg
    ? Math.round(kg * 1000) : 0
})
const packs = (item: Offer) => Math.ceil(grams.value / Math.round(Number(item.weight_kg) * 1000))
const total = (item: Offer) => packs(item) * Math.round(Number(item.price_rub) * 100) / 100
const matches = computed(() => {
  const term = search.value.toLowerCase().trim()
  return items.value.filter(item => [item.product, item.supplier].some(field => field.toLowerCase().includes(term)))
})
const rows = computed(() => filter.value
  ? matches.value.filter(item => item.product === filter.value).sort((a, b) => grams.value ? total(a) - total(b) : unitPrice(a) - unitPrice(b))
  : matches.value)

async function request(action: () => Promise<void>) {
  busy.value = true
  error.value = ''
  try {
    await action()
  } catch (e: any) {
    error.value = typeof e.data?.detail === 'string' ? e.data.detail : 'Проверьте данные и соединение с сервером.'
    if (e.status === 403) await auth.fetchUser()
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  form.offered_on = new Date().toLocaleDateString('sv-SE')
  request(async () => { items.value = await api<Offer[]>('/offers') })
})

function merge(saved: Offer[]) {
  if (!saved.length) return
  search.value = ''
  items.value.push(...saved)
  items.value.sort((a, b) => b.offered_on.localeCompare(a.offered_on) || b.id - a.id)
  filter.value = saved.every(item => item.product === saved[0].product) ? saved[0].product : ''
}

function add() {
  if (busy.value) return
  request(async () => {
    const saved = await api<Offer>('/offers', { method: 'POST', body: { ...form } })
    merge([saved])
    panel.value = null
    form.supplier = ''
    form.price_rub = ''
  })
}

function remove(row: Offer) {
  if (!confirm('Удалить предложение поставщика «' + row.supplier + '»?')) return
  request(async () => {
    await api('/offers/' + row.id, { method: 'DELETE' })
    items.value = items.value.filter(item => item.id !== row.id)
    if (!products.value.includes(filter.value)) filter.value = ''
  })
}
</script>

<style scoped>
.editor { position:relative; margin-bottom:20px }
.dismiss,.remove { display:grid; place-items:center; padding:7px; color:var(--muted); border-radius:9px }
.dismiss { position:absolute; right:14px; top:14px }
.dismiss:hover { background:var(--soft) }
.editor :deep(.top) { padding-right:38px }
.editor :deep(.import-panel) { border-radius:var(--radius); padding:22px }
form { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); align-items:end; gap:18px }
form h2 { grid-column:1/-1 }
.price-list { padding:0; overflow:hidden }
.filters { display:flex; align-items:end; gap:16px; padding:22px 24px }
.filters label { flex:1; max-width:320px }
.search { margin-left:auto }
.search span { display:block; position:relative }
.search svg { position:absolute; left:12px; top:13px; color:var(--muted) }
.search input[type=search] { padding-left:38px }
.estimate { background:#eff7e3; display:flex; align-items:flex-start; gap:12px; margin:0 24px 20px; padding:18px; border-radius:12px; overflow-wrap:anywhere }
.estimate p,.estimate small { font-size:13px; color:#4b624f }
.sheet { overflow:auto }
table { width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; font-size:14px }
th,td { text-align:right; white-space:nowrap; padding:13px 15px; border-block:1px solid #e8ede7 }
th { background:#f7f9f5; color:var(--muted); font-size:12px; font-weight:700 }
th svg { width:15px }
td:nth-child(-n+3),th:nth-child(-n+3) { text-align:left }
td:first-child,th:first-child { padding-left:24px; color:var(--muted) }
td:nth-child(2),td:nth-child(3) { min-width:105px; max-width:230px; white-space:normal; overflow-wrap:anywhere }
td:last-child { width:58px }
.remove:hover { color:#ab4837; background:#fff1ed }
.remove svg { width:17px }
tbody tr:hover { background:#f9fbf6 }
.best { background:#f0f9e6 }
.hint { padding:16px 24px; display:flex; align-items:center; gap:9px; font-size:13px }
[role=alert] { padding-inline:16px }
@media(max-width:740px) {
  .page-head .actions { width:100% }
  .actions button { flex:auto }
  form { grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px }
  .filters { padding:16px; display:grid; grid-template-columns:1fr; gap:10px }
  .filters label { margin:0; max-width:none }
  .estimate { margin:0 14px 14px; padding:14px }
  .hint { padding:14px }
}
@media(max-width:520px) { form { grid-template-columns:minmax(0,1fr) } }
@media(max-width:740px) {
  table,tbody { display:block }
  thead { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%) }
  tbody tr {
    display:grid; position:relative; grid-template-columns:repeat(3,minmax(0,1fr));
    gap:10px 6px; border-top:1px solid var(--line); padding:16px;
  }
  tbody td:nth-child(n) { min-width:0; max-width:none; width:auto; padding:0; border:0; white-space:normal; overflow-wrap:anywhere; text-align:left }
  tbody td:first-child { grid-column:1/-1; padding-right:34px; font-size:12px }
  tbody td:nth-child(2) { grid-column:1/-1; grid-row:2 }
  tbody td:nth-child(3) { grid-column:1/-1; grid-row:3; font-weight:700; font-size:15px }
  tbody td:last-child { position:absolute; top:7px; right:9px }
  td[data-label]::before { content:attr(data-label); display:block; font-size:11px; color:var(--muted); margin-bottom:2px }
  tbody td:nth-last-child(2) { text-align:right }
  tbody td:nth-child(8) { grid-column:2/4 }
}
</style>
