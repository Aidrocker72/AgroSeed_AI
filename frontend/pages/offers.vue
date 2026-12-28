<template>
  <div class="offers">
    <h1>Предложения поставщиков</h1>
    <p>Указывайте цену за упаковку с учётом одинаковых условий доставки и НДС. Сравнение по весу подходит для семян, которые продаются в килограммах.</p>
    <form v-if="auth.user?.active !== false" @submit.prevent="add">
      <label>Культура и сорт
        <input v-model.trim="form.product" list="products" placeholder="Пшеница, сорт" required maxlength="160" />
        <datalist id="products"><option v-for="name in products" :key="name" :value="name" /></datalist>
      </label>
      <label>Поставщик<input v-model.trim="form.supplier" required maxlength="120" placeholder="Название" /></label>
      <label>Дата цены<input v-model="form.offered_on" required type="date" /></label>
      <label>Вес, кг<input v-model="form.weight_kg" type="number" step="0.001" min="0.001" max="9999999.999" required placeholder="25" /></label>
      <label>Цена упаковки, ₽<input v-model="form.price_rub" type="number" step="0.01" min="0.01" max="9999999999.99" required placeholder="3500" /></label>
      <button :disabled="busy">Добавить</button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
    <div v-if="items.length" class="toolbar">
      <label>Показать предложения
        <select v-model="filter">
          <option value="">Все сорта по дате</option>
          <option v-for="name in products" :key="name" :value="name">{{ name }}</option>
        </select>
      </label>
      <span v-if="filter">По возрастанию цены за кг · {{ rows.length }} шт.</span>
    </div>
    <div v-if="items.length" class="sheet">
      <table>
        <thead><tr><th>Дата</th><th>Сорт</th><th>Поставщик</th><th>Вес, кг</th><th>Упаковка, ₽</th><th>₽ / кг</th><th></th></tr></thead>
        <tbody>
          <tr v-for="row in rows" :key="row.id">
            <td>{{ row.offered_on.split('-').reverse().join('.') }}</td>
            <td>{{ row.product }}</td><td>{{ row.supplier }}</td>
            <td>{{ Number(row.weight_kg).toLocaleString('ru-RU') }}</td>
            <td>{{ money.format(Number(row.price_rub)) }}</td>
            <td><strong>{{ money.format(unitPrice(row)) }}</strong></td>
            <td><button class="remove" :disabled="busy" @click="remove(row)">Удалить</button></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else-if="!error" class="empty">{{ busy ? 'Загрузка…' : 'Здесь появятся цены вашей компании. Добавьте предложения по одному сорту и выберите его для сравнения.' }}</p>
  </div>
</template>

<script setup lang="ts">
definePageMeta({ middleware: 'auth' })
interface Offer {
  id: number
  product: string
  supplier: string
  offered_on: string
  weight_kg: string
  price_rub: string
}
const auth = useAuthStore()
const api = useApi()
const items = ref<Offer[]>([])
const filter = ref('')
const error = ref('')
const busy = ref(true)
const form = reactive({ product: '', supplier: '', offered_on: '', price_rub: '', weight_kg: '' })
const money = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const products = computed(() => [...new Set(items.value.map(item => item.product))].sort())
const unitPrice = (item: Offer) => Number(item.price_rub) / Number(item.weight_kg)
const rows = computed(() => filter.value
  ? items.value.filter(item => item.product === filter.value).sort((a, b) => unitPrice(a) - unitPrice(b))
  : items.value)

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

function add() {
  if (busy.value) return
  request(async () => {
    const saved = await api<Offer>('/offers', { method: 'POST', body: { ...form } })
    items.value.push(saved)
    items.value.sort((a, b) => b.offered_on.localeCompare(a.offered_on) || b.id - a.id)
    filter.value = saved.product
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
.offers { width: min(1120px, 94%); margin: 2.5rem auto; color: #173a2b; }
h1 { font-size: clamp(1.6rem, 3vw, 2.15rem); letter-spacing: -.025em; }
p { color: #506258; max-width: 760px; margin: .75rem 0 1.5rem; line-height: 1.55; }
form, .sheet, .empty { border: 1px solid #dfe7e2; border-radius: .85rem; background: white; }
form { display: grid; grid-template-columns: 1.4fr 1.2fr 1.1fr .75fr 1fr auto; gap: .85rem; padding: 1.25rem; align-items: end; }
label { display: grid; gap: .5rem; font-size: .85rem; font-weight: 600; min-width: 0; }
input, select, button { font: inherit; font-size: .94rem; border-radius: .45rem; height: 42px; }
input, select { width: 100%; padding: 0 .65rem; min-width: 0; border: 1px solid #bacbc0; font-weight: 400; background: white; color: #183527; }
button { border: 0; background: #206241; color: white; padding: 0 1rem; cursor: pointer; }
button:disabled { opacity: .6; cursor: wait; }
.remove { padding: 0; background: none; color: #934537; }
.toolbar { display: flex; flex-wrap: wrap; gap: 1rem; align-items: end; margin: 2rem 0 1rem; color: #476254; font-size: .9rem; }
.toolbar label { max-width: 100%; }
.sheet { overflow: auto; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th, td { padding: .8rem 1rem; text-align: left; white-space: nowrap; }
td:nth-child(2), td:nth-child(3) { min-width: 10rem; max-width: 18rem; white-space: normal; overflow-wrap: anywhere; }
th { background: #edf4ef; font-size: .88rem; }
td { border-top: 1px solid #edf1ee; }
.empty { padding: 2rem; margin-top: 2rem; max-width: none; }
[role=alert] { color: #923424; }
@media (max-width: 1000px) { form { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 520px) { form { grid-template-columns: 1fr; } }
</style>
