<template>
  <div class="workspace" @keydown.esc="close">
    <header class="mobile-bar">
      <Brand :to="home" />
      <button aria-label="Открыть меню" :aria-expanded="opened" @click="toggle"><Menu /></button>
    </header>
    <div v-if="opened" class="scrim" @click="close" />
    <aside :class="{ opened }">
      <div class="side-head">
        <Brand :to="home" @click="close" />
        <button ref="dismiss" class="close" aria-label="Закрыть меню" @click="close"><X /></button>
      </div>
      <nav aria-label="Основное меню">
        <div v-for="group in groups" :key="group.name">
          <div class="eyebrow">{{ group.name }} <span v-if="group.demo">Демо</span></div>
          <NuxtLink v-for="item in group.links" :key="item.to" :to="item.to" @click="close"
            :class="{ current: route.path.startsWith('/forecast/') && item.to === '/dashboard' }">
            <component :is="item.icon" />{{ item.label }}
          </NuxtLink>
        </div>
      </nav>
      <NuxtLink v-if="!user?.is_admin" to="/subscription" class="plan" @click="close">
        <div><CreditCard />{{ user?.is_trial ? 'Пробный доступ' : 'Подписка' }}<ChevronRight /></div>
        <small v-if="user">{{ user.suspended ? 'Только просмотр' : user.active ? 'До ' + expiry : 'Доступ истёк' }}</small>
        <small v-else>Условия доступа</small>
      </NuxtLink>
      <div class="profile">
        <span class="avatar">{{ user?.company?.slice(0,1).toUpperCase() || 'А' }}</span>
        <NuxtLink :to="user?.is_admin ? '/admin' : '/subscription'" @click="close"><b>{{ user?.company || 'Мой кабинет' }}</b><small>{{ user?.email }}</small></NuxtLink>
        <button @click="auth.logout" title="Выйти" aria-label="Выйти"><LogOut /></button>
      </div>
    </aside>
    <div class="content" :inert="opened">
      <div class="context">
        <span><PanelsTopLeft />Кабинет <ChevronRight /> <b>{{ title }}</b></span>
        <span v-if="today"><CalendarDays />{{ today }}</span>
      </div>
      <main>
        <div v-if="user && !user.is_admin && !user.active && route.path !== '/subscription'" class="notice">
          <LockKeyhole /><div>{{ user.suspended ? 'Доступен только просмотр.' : 'Срок доступа истёк. История сохранена.' }} <NuxtLink to="/subscription">Как продлить доступ</NuxtLink></div>
        </div>
        <div v-if="demo" class="notice">
          <Info /><div><b>Демонстрационный прогноз.</b> Цены рассчитаны или сгенерированы. Прайсы компании в расчёте не участвуют.</div>
        </div>
        <slot />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Building2, History, FileSpreadsheet, ChartSpline, GitCompareArrows, ChartNoAxesCombined, Menu, X, LogOut, CreditCard, ChevronRight, CalendarDays, PanelsTopLeft, Info, LockKeyhole } from '@lucide/vue'
const clientGroups = [
  { name: 'Закупки', demo: false, links: [
    { to: '/offers', icon: FileSpreadsheet, label: 'Прайсы' },
    { to: '/analytics', icon: ChartNoAxesCombined, label: 'Аналитика цен' },
  ] },
  { name: 'Прогнозирование', demo: true, links: [
    { to: '/dashboard', icon: ChartSpline, label: 'Прогнозы' },
    { to: '/compare', icon: GitCompareArrows, label: 'Сравнение культур' },
  ] },
]
const auth = useAuthStore()
const { user } = storeToRefs(auth)
const route = useRoute()
const ownerGroups = [
  { name:'Управление', demo:false, links:[
    { to:'/admin', icon:Building2, label:'Компании' },
    { to:'/admin/history', icon:History, label:'Журнал доступа' },
  ] },
]
const home = computed(() => user.value?.is_admin ? '/admin' : '/offers')
const groups = computed(() => user.value?.is_admin ? ownerGroups : clientGroups)
const opened = ref(false)
const dismiss = ref<HTMLButtonElement>()
const today = ref('')
const title = computed(() => [...ownerGroups, ...clientGroups].flatMap(g => g.links).find(l => l.to === route.path)?.label ||
  (route.path === '/subscription' ? 'Подписка' : 'Прогноз'))
const demo = computed(() => ['/dashboard', '/compare'].includes(route.path) || route.path.startsWith('/forecast/'))
const expiry = computed(() => user.value && new Date(user.value.access_until).toLocaleDateString('ru-RU', { day:'numeric', month:'long', year:'numeric' }))
useHead(() => ({ title: title.value + ' · AgroSeed AI' }))
function close() { opened.value = false }
async function toggle() {
  opened.value = !opened.value
  await nextTick()
  if (opened.value) dismiss.value?.focus()
}
onMounted(() => {
  const date = new Date().toLocaleDateString('ru-RU', { weekday:'long', day:'numeric', month:'long' })
  today.value = date.charAt(0).toUpperCase() + date.slice(1)
  if (!auth.user) auth.fetchUser()
  window.addEventListener('resize', close)
})
onUnmounted(() => window.removeEventListener('resize', close))
watch(user, account => {
  if (account?.is_admin && !route.path.startsWith('/admin')) navigateTo('/admin', {replace:true})
})
watch(() => route.path, () => { close(); if (auth.isAuthenticated) auth.fetchUser() })
</script>

<style scoped>
.workspace { --side:245px; min-height:100dvh }
aside { z-index:20; position:fixed; inset:0 auto 0 0; display:flex; flex-direction:column; width:var(--side); padding:30px 17px 18px; background:#12372c; color:white; overflow-y:auto }
.side-head,.profile,.context,.context span,.plan div { display:flex; align-items:center; gap:10px }
.side-head { padding:0 10px; margin-bottom:48px; justify-content:space-between }
nav { flex:1 }
nav>div { margin-bottom:36px }
.eyebrow { padding:0 12px; font-size:10px; color:#98b3a5; margin-bottom:12px; letter-spacing:.11em }
.eyebrow span { background:#ffffff16; padding:3px 6px; color:#c6d6c9; margin-left:5px; border-radius:5px; font-size:9px }
a { color:inherit; text-decoration:none }
nav a { display:flex; align-items:center; gap:12px; padding:13px 14px; border-radius:10px; margin-top:5px; color:#deebe3; font-weight:600; font-size:14px }
nav a:hover,.plan:hover,button:hover { background:#ffffff12 }
nav a.router-link-active,nav a.current { background:var(--lime); color:#183c2b; font-weight:750 }
.plan { display:block; background:#ffffff09; border:1px solid #ffffff24; border-radius:13px; padding:15px; font-size:14px; font-weight:650; margin-bottom:20px }
.plan.router-link-active { border-color:var(--lime) }
.plan div svg:first-child { color:var(--lime) }
.plan div svg:last-child { margin-left:auto; width:15px }
small { color:#b4c9bd; display:block; font-size:12px; font-weight:500 }
.plan small { margin-top:6px }
.profile { padding:19px 2px 0; border-top:1px solid #ffffff21 }
.avatar { flex:none; width:35px; height:35px; display:grid; place-items:center; font-weight:750; color:#244e3c; background:#d5e5c6; border-radius:50% }
.profile a { min-width:0; flex:1; font-size:13px }
.profile b, .profile small { display:block; white-space:nowrap; text-overflow:ellipsis; overflow:hidden }
button { padding:7px; border-radius:8px }
.mobile-bar,.close { display:none }
.content { margin-left:var(--side); --gutter:clamp(24px,3.8vw,72px) }
.context { min-height:73px; padding:0 var(--gutter); justify-content:space-between; border-bottom:1px solid var(--line); font-size:13px; font-weight:550; color:var(--muted) }
.context svg { width:16px }

.context b { color:var(--ink) }
main { max-width:1420px; margin:auto; padding:36px var(--gutter) 60px }
.notice { padding:13px 16px; display:flex; align-items:center; gap:10px; color:#76511b; font-size:13px; border-radius:12px; background:#fff1ce; margin-bottom:24px }
@media(max-width:960px) {
  .content { margin-left:0; --gutter:clamp(16px,4vw,32px) }
  .context { display:none }
  .mobile-bar { display:flex; justify-content:space-between; align-items:center; padding:14px var(--gutter,18px); border-bottom:1px solid var(--line); background:white }
  .mobile-bar svg { width:24px; height:24px }
  main { padding-top:24px }
  aside { display:none; width:min(302px,90vw) }
  aside.opened { display:flex }
  .close { display:block }
  .scrim { position:fixed; inset:0; background:#0b211d66; z-index:19 }
}
</style>
