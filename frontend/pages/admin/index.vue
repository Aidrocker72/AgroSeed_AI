<template>
  <div class="page-head">
    <div><h1>Компании</h1><p>Клиенты сервиса и сроки доступа</p></div>
    <button class="btn secondary" :disabled="loading" @click="load"><RefreshCw />Обновить</button>
  </div>
  <div class="stats" aria-label="Фильтр по статусу">
    <button v-for="tab in tabs" :key="tab.key" class="card" :aria-pressed="status === tab.key" @click="filter(tab.key)">
      <span>{{ tab.label }}</span><component :is="tab.icon" />
      <strong>{{ data ? data.summary[tab.key] || 0 : '—' }}</strong>
    </button>
  </div>
  <p v-if="message" class="success" role="status"><CheckCircle2 />{{ message }}</p>
  <section class="card listing">
    <div class="tools">
      <h2>{{ currentLabel }}</h2>
      <label class="search"><Search /><input v-model="query" type="search" maxlength="150" aria-label="Поиск компании" placeholder="Название или почта" /></label>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <div v-else-if="loading && !data" class="empty">Загрузка компаний…</div>
    <div v-else-if="!data?.total" class="empty">
      <Building2 /><h2>{{ !data?.summary.all ? 'Клиентов пока нет' : 'Ничего не найдено' }}</h2>
      <p v-if="!data?.summary.all">Новые компании появятся здесь после регистрации на сайте.</p>
      <button v-else class="btn secondary" @click="query='';filter('all')">Сбросить фильтры</button>
    </div>
    <div v-else :aria-busy="loading" class="results">
      <div class="row heading">
        <span>Компания</span><span>Доступ</span><span>Срок до</span><span>Предложения</span><span>Прогнозы</span>
      </div>
      <button v-for="entry in data.items" :key="entry.id" class="row client"
        :disabled="loading" @click="selected=entry">
        <span class="identity">
          <span class="initial">{{ entry.name.slice(0,1).toUpperCase() }}</span>
          <span><b>{{ entry.name }}</b><small>{{ entry.contacts[0]?.email }}</small></span>
        </span>
        <span class="tag" :class="entry.status">{{ statusLabel[entry.status] }}</span>
        <span class="expiry">{{ dateTime(entry.access_until).split(',')[0] }}</span>
        <span class="count">{{ entry.offers }}<small> · цены</small></span>
        <span class="count">{{ entry.forecasts }}<small> · прогнозы</small></span>
        <ChevronRight />
      </button>
    </div>
    <footer v-if="data?.total && !error">
      <span>{{ (page-1)*size+1 }}–{{ Math.min(page*size,data.total) }} из {{ data.total }}</span>
      <button aria-label="Предыдущая страница" :disabled="page === 1 || loading" @click="page--; load()"><ChevronLeft /></button>
      <button aria-label="Следующая страница" :disabled="page*size >= data.total || loading" @click="page++; load()"><ChevronRight /></button>
    </footer>
  </section>
  <p class="note"><Info />Выберите компанию, чтобы изменить доступ. Счётчики показывают сохранённые записи.</p>
  <CompanyAccess v-if="selected" :company="selected" @close="selected=null" @saved="saved" @stale="load" />
</template>
<script setup lang="ts">
import { Building2, CalendarClock, CheckCircle2, ChevronLeft, ChevronRight, CreditCard, Info, LockKeyhole, RefreshCw, Search, Timer } from '@lucide/vue'
import { dateTime, statusLabel, type Company, type CompanyList, type AccessStatus } from '~/types/admin'
definePageMeta({ middleware:'auth' })
const tabs = [
  { key:'all', label:'Все компании', icon:Building2 },
  { key:'paid', label:'Подписка', icon:CreditCard },
  { key:'trial', label:'Пробный срок', icon:Timer },
  { key:'expired', label:'Срок истёк', icon:CalendarClock },
  { key:'suspended', label:'Только просмотр', icon:LockKeyhole },
] as const
const api = useApi()
const size = 15
const page = ref(1)
const status = ref<AccessStatus | 'all'>('all')
const currentLabel = computed(() => tabs.find(t => t.key === status.value)?.label)
const query = ref('')
const data = ref<CompanyList>()
const selected = ref<Company | null>(null)
const loading = ref(true)
const error = ref('')
const message = ref('')
let timer: ReturnType<typeof setTimeout>
let latest = 0

async function load() {
  clearTimeout(timer)
  const id = ++latest
  loading.value = true
  error.value = ''
  try {
    const result = await api<CompanyList>('/admin/companies', {
      query: { q:query.value.trim(), status:status.value, page:page.value, size },
    })
    if (latest !== id) return
    if (!result.items.length && page.value > 1) {
      page.value = Math.max(1, Math.ceil(result.total/size))
      await load()
      return
    }
    data.value = result
  } catch (e:any) {
    if (latest !== id) return
    if (e.status === 403) await navigateTo('/offers')
    else error.value = 'Не удалось загрузить список. Повторите попытку.'
  } finally { if (latest === id) loading.value = false }
}
function filter(key:AccessStatus | 'all') {
  status.value = key
  page.value = 1
  message.value = ''
  load()
}
function saved(text:string) {
  message.value = text
  load()
}
watch(query, () => {
  latest++
  loading.value = true
  clearTimeout(timer)
  timer = setTimeout(() => filter(status.value), 250)
})
onMounted(load)
onUnmounted(() => { latest++; clearTimeout(timer) })
</script>
<style scoped>
.stats { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:14px; margin-bottom:22px }
.stats button { text-align:left; display:grid; grid-template-columns:1fr auto; gap:8px; align-items:start; padding:18px; font-size:13px; font-weight:650; color:var(--muted) }
.stats strong { font-size:30px; color:var(--ink); grid-column:1/-1; line-height:1 }
.stats button:hover { border-color:#84b376 }
.stats button[aria-pressed=true] { background:var(--pine); color:#e4eedf; border-color:var(--pine) }
.stats button[aria-pressed=true] strong { color:white }
.stats button[aria-pressed=true] svg { color:var(--lime) }
.listing { padding:0; overflow:hidden }
.tools,footer,.success,.note { display:flex; align-items:center; gap:10px }
.tools { padding:20px; justify-content:space-between; flex-wrap:wrap }
.search { position:relative; width:min(315px,100%) }
.search svg { position:absolute; left:13px; top:13px; color:var(--muted) }
.search input[type=search] { padding-left:40px; margin:0 }
.row { display:grid; grid-template-columns:minmax(0,2fr) minmax(120px,1fr) 110px 110px 88px 20px; align-items:center; gap:12px; text-align:left; width:100%; padding:16px 21px; border-bottom:1px solid #e8ede7; font-size:14px; font-variant-numeric:tabular-nums }
.heading { background:#f6f9f4; color:var(--muted); font-size:12px; font-weight:650; padding-block:12px }
.client:hover { background:#f8fbf6 }
.identity { min-width:0; display:flex; align-items:center; gap:12px }
.identity span:last-child { min-width:0 }
.identity b,.identity small { display:block; white-space:nowrap; text-overflow:ellipsis; overflow:hidden }
.identity small { color:var(--muted); font-size:12px }
.initial { flex:none; background:#e8f0df; color:#38684c; border-radius:12px; display:grid; place-items:center; height:38px; width:38px; font-weight:750 }
.client:nth-child(3n) .initial { background:#fff0d6; color:#83531d }
.client:nth-child(3n+1) .initial { background:#e1eeef; color:#276056 }
.tag { justify-self:start }
.trial { color:#3e547c; background:#edf2fc }
.expired { color:#9c4c28; background:#fff0df }
.suspended { color:#864044; background:#fce6e6 }
.count,.heading span:nth-child(n+4) { text-align:center }
.count small { display:none }
footer { justify-content:end; padding:12px 20px; font-size:13px; color:var(--muted) }
footer button { border-radius:8px; padding:7px; border:1px solid var(--line) }
.note { margin-top:16px; font-size:13px }
.success { background:#e3f3d9; margin-bottom:16px; color:var(--green); padding:12px 20px; border-radius:12px; overflow-wrap:anywhere }
[role=alert] { padding:12px 24px }
@media(max-width:1180px) {
  .stats { gap:8px }
  .stats button { padding:13px; grid-template-columns:1fr; font-size:12px }
  .stats svg { display:none }
  .row { grid-template-columns:minmax(0,2fr) 124px 88px 90px 70px 16px; padding:14px; gap:8px; font-size:13px }
  .heading { font-size:11px }
}
@media(max-width:740px) {
  .stats { grid-template-columns:repeat(2,minmax(0,1fr)) }
  .stats button { display:flex; justify-content:space-between; align-items:center; border-radius:12px }
  .stats strong { font-size:20px }
  .stats button:first-child { grid-column:1/-1 }
  .stats svg,.count small { display:inline }
  .stats button:not(:first-child) svg,.heading { display:none }
  .row { grid-template-columns:repeat(2,minmax(0,1fr)); padding:16px; position:relative }
  .identity { grid-column:1/-1; padding-right:26px }
  .client svg { position:absolute; top:26px; right:14px }
  .expiry { text-align:right }
  .expiry::before { content:'До ' }
  .count { color:var(--muted); text-align:left }
  .count:nth-child(5) { text-align:right }
  .tools { padding:16px }
  .search { width:100% }
}
</style>
