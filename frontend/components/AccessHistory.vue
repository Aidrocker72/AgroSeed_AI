<template>
  <div class="history">
    <p v-if="busy">Загрузка журнала…</p>
    <p v-else-if="failed" role="alert">Не удалось загрузить журнал. <button @click="load">Повторить</button></p>
    <p v-else-if="!entries.length">Изменений доступа пока нет.</p>
    <article v-for="entry in entries" :key="entry.id">
      <span class="symbol"><History /></span>
      <div>
        <b v-if="!companyId">{{ entry.company }} · № {{ entry.company_id }}</b>
        <div>{{ descriptions[entry.action] }}<strong v-if="entry.days"> · +{{ entry.days }} дн.</strong></div>
        <p v-if="entry.days">{{ dateTime(entry.previous_until) }} → {{ dateTime(entry.access_until) }}</p>
        <small>{{ dateTime(entry.created_at) }} · {{ entry.actor }}</small>
      </div>
    </article>
  </div>
</template>
<script setup lang="ts">
import { History } from '@lucide/vue'
import { dateTime, type AccessEvent } from '~/types/admin'
const props = defineProps<{companyId?:number}>()
const api = useApi()
const entries = ref<AccessEvent[]>([])
const failed = ref(false)
const busy = ref(true)
const descriptions = {
  renew:'Подписка продлена', trial:'Пробный срок продлён',
  suspend:'Включён режим просмотра', resume:'Ограничение снято',
}
async function load() {
  failed.value = false
  busy.value = true
  try {
    entries.value = await api<AccessEvent[]>(props.companyId ? '/admin/companies/' + props.companyId + '/history' : '/admin/history')
  } catch { failed.value = true }
  finally { busy.value = false }
}
onMounted(load)
</script>
<style scoped>
.history { font-size:14px; overflow-wrap:anywhere }
article { display:flex; align-items:start; gap:14px; padding:16px 0; line-height:1.75 }
article+article { border-top:1px solid var(--line) }
.symbol { display:grid; place-items:center; background:var(--soft); border-radius:12px; color:var(--green); width:36px; height:36px; flex:none }
p,small { font-size:13px; color:var(--muted) }
button { text-decoration:underline }
</style>
