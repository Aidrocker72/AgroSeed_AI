<template>
  <div class="landing">
    <header>
      <Brand />
      <NuxtLink v-if="auth.isAuthenticated" class="btn" to="/offers">В кабинет <ArrowUpRight /></NuxtLink>
      <NuxtLink v-else class="btn secondary" to="/login">Войти <ArrowUpRight /></NuxtLink>
    </header>
    <main>
      <section>
        <div class="intro">
          <div class="kicker"><Wheat /> Закупка семян</div>
          <h1>Сравните прайсы.<br>Выберите выгодную<br><em>фасовку.</em></h1>
          <p>Загрузите предложения поставщиков и укажите нужный вес. AgroSeed AI рассчитает стоимость всей партии с учётом целых упаковок.</p>
          <NuxtLink class="btn" :to="auth.isAuthenticated ? '/offers' : '/register'">
            {{ auth.isAuthenticated ? 'Открыть прайсы' : 'Создать кабинет' }} <ArrowRight />
          </NuxtLink>
        </div>
      </section>
      <div class="benefits">
        <article v-for="item in features" :key="item.title">
          <component :is="item.icon" />
          <div><h2>{{ item.title }}</h2><p>{{ item.text }}</p></div>
        </article>
      </div>
    </main>
    <footer>Региональные прогнозы работают в деморежиме на расчётных и сгенерированных данных.</footer>
  </div>
</template>

<script setup lang="ts">
import { ArrowUpRight, ArrowRight, Wheat, Files, Calculator, ChartSpline } from '@lucide/vue'
definePageMeta({ layout: false })
const auth = useAuthStore()
const features = [
  { icon: Files, title: 'Прайсы в одном месте', text: 'Импорт из Excel и CSV с проверкой ошибок и повторов.' },
  { icon: Calculator, title: 'Расчёт закупки', text: 'Количество упаковок и итоговая сумма для каждого предложения.' },
  { icon: ChartSpline, title: 'История цен', text: 'Динамика стоимости килограмма по сорту и поставщику.' },
]
useHead({ title: 'AgroSeed AI — сравнение цен на семена' })
</script>

<style scoped>
.landing { margin:auto; max-width:1680px; padding:0 clamp(16px,4vw,70px) }
header { display:flex; align-items:center; justify-content:space-between; padding:24px 6px }
section { position:relative; isolation:isolate; overflow:hidden; background:#e9efdc; border-radius:30px }
section::before { content:""; position:absolute; inset:0; z-index:-1; background:linear-gradient(to bottom,#e7efdf 0%,transparent 38%),url(/valley.svg) right bottom / auto 91% no-repeat }
section::after { content:""; position:absolute; inset:0; z-index:-1; background:linear-gradient(90deg,#eff2df 5%,#eff2dff7 34%,transparent 69%) }
.intro { padding:clamp(54px,6vw,104px) 6%; color:var(--pine) }
.kicker { display:inline-flex; align-items:center; gap:9px; font-size:14px; font-weight:700; color:#396445; margin-bottom:22px }
h1 { font-size:clamp(44px,4.5vw,76px); letter-spacing:-.06em; line-height:1.04; font-weight:770 }
em { color:#437443; font-style:normal }
.intro p { margin:25px 0 32px; font-size:clamp(16px,1.24vw,21px); max-width:min(445px,46%); color:#385541; font-weight:500; text-wrap:pretty }
.intro .btn { min-height:54px; padding:0 24px; gap:24px; background:var(--pine); font-size:16px }
.intro .btn:hover { background:#275f44 }
.benefits { display:grid; grid-template-columns:repeat(3,1fr); gap:4%; padding:46px 2% }
article { display:flex; gap:16px }
article svg.lucide { box-sizing:content-box; background:#e3ecd9; color:#345e42; width:24px; height:24px; border-radius:14px; padding:12px }
h2 { font-size:18px; margin:2px 0 8px }
article p,footer { font-size:14px }
footer { border-top:1px solid var(--line); padding:22px 0; color:var(--muted) }
@media(max-width:980px) {
  section::before { background-size:100% 100%,auto 74% }
  section::after { background:linear-gradient(90deg,#eff2df 6%,#eff2dfee 35%,transparent 75%) }
  .benefits { grid-template-columns:1fr; gap:22px; padding:30px 0 }
}
@media(max-width:720px) {
  header { padding:16px 0 }
  section { border-radius:20px; background:#eff2df }
  section::before { background:linear-gradient(#eff2df,transparent 30%),url(/valley.svg) 87% bottom / auto 100% no-repeat; height:260px; top:auto }
  section::after { display:none }
  .intro { padding:32px 6% 232px }
  h1 { font-size:clamp(26px,8.35vw,48px) }
  .intro p { max-width:440px; margin:18px 0; font-size:15px }
  .intro .btn { min-height:46px; font-size:14px }
}
</style>
