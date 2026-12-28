<template>
  <section class="import-panel" aria-label="Импорт прайса">
    <div class="top">
      <h2>Импорт прайса</h2>
      <a href="/offers-template.csv" download>Скачать шаблон CSV</a>
    </div>
    <p>В первой строке укажите названия столбцов из шаблона. Для Excel используйте первый лист и значения без формул. Дату укажите в формате ДД.ММ.ГГГГ.</p>
    <div class="actions">
      <button type="button" class="outline" :disabled="busy" @click="picker?.click()">
        {{ filename ? 'Выбрать другой файл' : 'Выбрать файл' }}
      </button>
      <input ref="picker" hidden type="file" accept=".csv,.xlsx" @change="previewFile" />
      <span>{{ filename || 'CSV или XLSX · до 2 МБ · до 1 000 строк' }}</span>
    </div>
    <p v-if="busy" role="status">{{ preview ? 'Сохраняем предложения…' : 'Проверяем файл…' }}</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="preview">
      <div class="summary" role="status">
        <strong>К добавлению {{ ready.length }}</strong>
        <span>Повторы {{ preview.rows.length - ready.length }}</span>
        <span>Ошибки {{ preview.errors.length }}</span>
      </div>
      <details v-if="preview.errors.length" open>
        <summary>Строки с ошибками будут пропущены</summary>
        <ul><li v-for="e in preview.errors" :key="e.line">Строка {{ e.line }} — {{ e.messages.join('. ') }}</li></ul>
      </details>
      <div class="grid" v-if="preview.rows.length">
        <table>
          <thead><tr><th>Строка</th><th>Сорт</th><th>Поставщик</th><th>Дата</th><th>Вес, кг</th><th>Упаковка, ₽</th><th>Статус</th></tr></thead>
          <tbody>
            <tr v-for="{ line, offer, duplicate } in preview.rows" :key="line" :class="{ duplicate }">
              <td>{{ line }}</td><td>{{ offer.product }}</td><td>{{ offer.supplier }}</td>
              <td>{{ offer.offered_on.split('-').reverse().join('.') }}</td>
              <td>{{ offer.weight_kg.replace('.', ',') }}</td><td>{{ offer.price_rub.replace('.', ',') }}</td>
              <td>{{ duplicate ? 'Повтор' : 'Новая' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="actions">
        <button type="button" :disabled="busy || !ready.length" @click="save">Добавить в прайсы ({{ ready.length }})</button>
        <button type="button" class="outline" :disabled="busy" @click="reset">Отменить</button>
      </div>
    </template>
    <p v-if="result" role="status">{{ result }}</p>
  </section>
</template>

<script setup lang="ts">
import type { Offer } from '~/types/offer'
interface Preview {
  rows: { line: number; duplicate: boolean; offer: Omit<Offer, 'id'> }[]
  errors: { line: number; messages: string[] }[]
}
const emit = defineEmits<{ saved: [rows: Offer[]]; pending: [value: boolean] }>()
const api = useApi()
const auth = useAuthStore()
const picker = ref<HTMLInputElement>()
const preview = ref<Preview>()
const filename = ref('')
const error = ref('')
const result = ref('')
const busy = ref(false)
const ready = computed(() => preview.value?.rows.filter(row => !row.duplicate).map(row => row.offer) ?? [])

function reset() {
  preview.value = undefined
  error.value = result.value = filename.value = ''
}

async function run(action: () => Promise<void>) {
  busy.value = true
  emit('pending', true)
  error.value = ''
  try {
    await action()
  } catch (e: any) {
    error.value = typeof e.data?.detail === 'string' ? e.data.detail : 'Не удалось обработать прайс. Проверьте соединение и повторите попытку.'
    if (e.status === 403) await auth.fetchUser()
  } finally {
    busy.value = false
    emit('pending', false)
  }
}

function previewFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file || busy.value) return
  input.value = ''
  reset()
  filename.value = file.name
  const kind = file.name.split('.').pop()?.toLowerCase()
  if (kind !== 'csv' && kind !== 'xlsx') {
    error.value = 'Выберите файл CSV или XLSX.'
    return
  }
  if (file.size > 2 * 1024 * 1024) {
    error.value = 'Размер файла не должен превышать 2 МБ.'
    return
  }
  run(async () => {
    preview.value = await api<Preview>('/offers/import/preview', {
      method: 'POST', query: { kind }, body: file, headers: { 'Content-Type': 'application/octet-stream' },
    })
  })
}

function save() {
  if (busy.value || !ready.value.length) return
  run(async () => {
    const saved = await api<Offer[]>('/offers/import', { method: 'POST', body: { offers: ready.value } })
    const skipped = preview.value!.rows.length + preview.value!.errors.length - saved.length
    reset()
    emit('saved', saved)
    result.value = `Добавлено предложений — ${saved.length}. Пропущено — ${skipped}.`
  })
}
</script>

<style scoped>
.import-panel { padding: 1.25rem; background: white; border: 1px solid #dfe7e2; border-radius: .85rem; }
.top, .actions, .summary { display: flex; flex-wrap: wrap; gap: .85rem; align-items: center; }
.top { justify-content: space-between; }
h2 { font-size: 1.1rem; }
a { color: #206241; text-underline-offset: .2rem; }
p, span, li, a { line-height: 1.5; font-size: .92rem; overflow-wrap: anywhere; }
p, span { color: #506258; }
p, .actions, .summary, .grid, details { margin-top: 1rem; }
button { border: 1px solid #206241; border-radius: .45rem; color: white; background: #206241; font: inherit; padding: .65rem 1rem; cursor: pointer; }
button.outline { color: #206241; background: white; }
button:disabled { opacity: .5; cursor: default; }
details, [role=alert] { color: #8c371f; }
summary { cursor: pointer; }
ul { padding-left: 1.25rem; max-height: 8rem; overflow: auto; }
.grid { overflow: auto; max-height: 300px; border: 1px solid #dfe7e2; border-radius: .5rem; }
table { width: 100%; border-collapse: collapse; font-size: .9rem; }
th, td { padding: .65rem; text-align: left; white-space: nowrap; border-bottom: 1px solid #e8eee9; }
th { position: sticky; top: 0; background: #edf4ef; }
.duplicate { color: #6a716c; background: #f7f8f7; }
</style>
