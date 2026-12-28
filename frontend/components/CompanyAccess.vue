<template>
  <dialog ref="dialog" aria-labelledby="company-title" @cancel.prevent="close" @close="emit('close')">
    <div class="head">
      <span class="eyebrow">Компания № {{ company.id }}</span>
      <button aria-label="Закрыть" :disabled="saving" @click="close"><X /></button>
    </div>
    <h2 id="company-title">{{ company.name }}</h2>
    <p v-for="contact in company.contacts" :key="contact.email">
      {{ contact.email }}<small v-if="contact.created_at"> · с {{ dateTime(contact.created_at).split(',')[0] }}</small>
    </p>
    <div class="details">
      <p>{{ company.is_trial ? 'Пробный доступ' : 'Подписка' }} до <b>{{ dateTime(company.access_until) }}</b></p>
      <p>Прайсы · {{ company.offers }} предложений &nbsp; / &nbsp; Прогнозы · {{ company.forecasts }}</p>
      <p v-if="restricted"><b>Разрешён только просмотр.</b> Продление не снимает ограничение.</p>
    </div>
    <div v-if="!action" class="choices">
      <button class="btn" @click="choose('renew')"><CalendarPlus />{{ company.is_trial ? 'Оформить подписку' : 'Продлить подписку' }}</button>
      <button v-if="company.is_trial" class="btn secondary" @click="choose('trial')">Продлить пробный срок</button>
      <button class="btn" :class="restricted ? 'secondary' : 'danger'" @click="choose(restricted ? 'resume' : 'suspend')">
        <component :is="restricted ? Unlock : LockKeyhole" />{{ restricted ? 'Снять ограничение' : 'Только просмотр' }}
      </button>
    </div>
    <form v-else @submit.prevent="save">
      <h3>{{ action === 'renew' && company.is_trial ? 'Оформить подписку' : actionLabel[action] }}</h3>
      <template v-if="extending">
        <label>Количество дней
          <input v-model.number="days" type="number" min="1" max="3660" step="1" required />
        </label>
        <div class="presets">
          <button v-for="n in [7, 30, 90, 365]" :key="n" type="button" class="period-btn" :class="{active:days === n}" @click="days=n">{{ n }} дн.</button>
        </div>
        <p v-if="valid">Новый срок до <b>{{ newExpiry }}</b> по вашему времени.</p>
        <p v-if="action === 'renew'">Убедитесь, что оплата получена. Сервис не списывает деньги.</p>
      </template>
      <p v-else-if="action === 'suspend'">Клиент сможет читать историю, но не сможет добавлять, импортировать или удалять записи и запускать расчёты. Срок доступа продолжит идти.</p>
      <p v-else>Срок останется прежним. Если он уже истёк, для новых записей потребуется продление.</p>
      <p v-if="error" role="alert">{{ error }}</p>
      <div class="actions">
        <button type="button" class="btn secondary" :disabled="saving" @click="action=null">Назад</button>
        <button class="btn" :class="{danger:action==='suspend'}" :disabled="saving || !valid || conflict">{{ saving ? 'Сохранение…' : 'Подтвердить' }}</button>
      </div>
    </form>
    <details v-if="!action"><summary>Журнал доступа</summary><AccessHistory :company-id="company.id" /></details>
  </dialog>
</template>

<script setup lang="ts">
import { CalendarPlus, LockKeyhole, Unlock, X } from '@lucide/vue'
import { actionLabel, dateTime, type Company, type AccessAction } from '~/types/admin'
const props = defineProps<{company:Company}>()
const emit = defineEmits<{ close:[]; saved:[message:string]; stale:[] }>()
const api = useApi()
const dialog = ref<HTMLDialogElement>()
const action = ref<AccessAction | null>(null)
const days = ref(30)
const error = ref('')
const saving = ref(false)
const conflict = ref(false)
const restricted = computed(() => props.company.status === 'suspended')
const extending = computed(() => action.value === 'trial' || action.value === 'renew')
const valid = computed(() => !extending.value || (Number.isInteger(days.value) && days.value > 0 && days.value <= 3660))
const newExpiry = computed(() => {
  const start = Math.max(Date.now(), Date.parse(props.company.access_until))
  return dateTime(new Date(start + days.value * 86400000).toISOString())
})
function choose(next:AccessAction) {
  action.value = next
  days.value = next === 'trial' ? 7 : 30
  error.value = ''
}
function close() {
  if (!saving.value) dialog.value?.close()
}
async function save() {
  if (!action.value || !valid.value || saving.value || conflict.value) return
  const company = props.company
  saving.value = true
  error.value = ''
  try {
    const result = await api<{access_until:string}>('/admin/companies/' + company.id + '/access', {
      method:'POST',
      body:{action:action.value, version:company.version, days:extending.value ? days.value : undefined},
    })
    const message = extending.value ? 'Новый срок до ' + dateTime(result.access_until)
      : action.value === 'suspend' ? 'Включён режим просмотра' : 'Ограничение снято'
    emit('saved', company.name + ' · ' + message)
    dialog.value?.close()
  } catch (e:any) {
    error.value = typeof e.data?.detail === 'string' ? e.data.detail : 'Не удалось подтвердить изменение. Проверьте журнал.'
    if ([404,409].includes(e.status)) {
      conflict.value = true
      emit('stale')
    }
  } finally { saving.value = false }
}
onMounted(() => dialog.value?.showModal())
</script>

<style scoped>
dialog { margin:auto; width:min(510px,94vw); max-height:90dvh; border:0; border-radius:20px; padding:26px; color:var(--ink); overflow-wrap:anywhere; box-shadow:0 12px 80px #0f2d222d }
dialog::backdrop { background:#0b211d70 }
.head { display:flex; align-items:center; justify-content:space-between; margin-bottom:10px }
.head button { padding:5px }
h2 { font-size:24px; margin-bottom:6px }
p,small { font-size:14px }
.details { border-radius:13px; background:var(--canvas); padding:14px; margin:18px 0 }
.details p+p { margin-top:4px }
b { color:var(--ink) }
.choices,form { display:grid; gap:12px }
.presets { display:flex; flex-wrap:wrap; gap:6px }
.actions { margin-top:8px; justify-content:end }
details { margin-top:20px; border-top:1px solid var(--line); padding-top:16px }
summary { cursor:pointer; font-weight:700; font-size:14px }
@media(max-width:550px) { dialog { padding:18px } .period-btn { padding:7px } }
</style>
