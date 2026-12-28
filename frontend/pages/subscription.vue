<template>
  <div class="page-head"><h1>Подписка</h1></div>
  <div v-if="user" class="plans">
    <section class="card plan-info">
      <CreditCard /><h2>{{ user.is_trial ? 'Пробный доступ' : 'Подписка компании' }}</h2>
      <p v-if="user.suspended">Только просмотр · срок подписки до</p>
      <p v-else>{{ user.active ? 'Действует до' : 'Доступ завершён' }}</p>
      <strong>{{ new Date(user.access_until).toLocaleString('ru-RU', { dateStyle:'long', timeStyle:'short' }) }}</strong>
    </section>
    <section class="card">
      <h2>Кабинет компании</h2>
      <p>Компания</p><b>{{ user.company }}</b>
      <p>Электронная почта</p><b>{{ user.email }}</b>
    </section>
    <section class="card renew">
      <h2>{{ user.suspended ? 'Как восстановить доступ' : 'Как продлить доступ' }}</h2>
      <p v-if="user.suspended">Администратор ограничил изменения. Вы можете просматривать историю. Для восстановления обратитесь к администратору сервиса и укажите почту кабинета.</p>
      <template v-else>
      <p>Свяжитесь с администратором сервиса и укажите почту кабинета. После подтверждения оплаты администратор продлит доступ вручную. Автоматических списаний нет.</p>
      <p>После окончания срока можно просматривать и удалять сохранённые записи. Добавление прайсов и новые прогнозы станут доступны после продления.</p>
      </template>
      <button class="btn secondary" :disabled="loading" @click="refresh"><RefreshCw />{{ loading ? 'Проверяем…' : 'Проверить статус' }}</button>
      <span role="status">{{ message }}</span>
    </section>
  </div>
  <div v-else class="card"><p>{{ message || 'Загрузка данных кабинета…' }}</p>
    <button class="btn secondary" :disabled="loading" @click="refresh">Обновить</button>
  </div>
</template>
<script setup lang="ts">
import { CreditCard, RefreshCw } from '@lucide/vue'
definePageMeta({ middleware:'auth' })
const auth = useAuthStore()
const { user } = storeToRefs(auth)
const loading = ref(false)
const message = ref('')
async function refresh() {
  loading.value = true
  const info = await auth.fetchUser()
  loading.value = false
  message.value = info ? 'Проверено в ' + new Date().toLocaleTimeString('ru-RU') : 'Не удалось получить статус подписки.'
}
</script>
<style scoped>
.plans { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:20px; overflow-wrap:anywhere }
.plan-info { background:var(--pine); color:white }
.plan-info svg { width:28px; height:28px; color:var(--lime); margin-bottom:20px }
p { margin:18px 0 4px; font-size:14px }
.plan-info p { color:#c7dacd }
strong { font-size:21px }
.renew { grid-column:1/-1 }
.renew p { max-width:720px }
button { margin:20px 12px 0 0 }
span { color:var(--muted); font-size:13px }
@media(max-width:680px) { .plans { grid-template-columns:1fr } }
</style>
