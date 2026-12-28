<template>
  <main class="intro">
    <strong>AgroSeed AI</strong>
    <h1>Сравните цены на семена в разной фасовке</h1>
    <p>Запишите предложения поставщиков по одному сорту. Сервис пересчитает стоимость упаковки в рубли за килограмм и сохранит историю цен вашей компании.</p>
    <div v-if="auth.isAuthenticated"><NuxtLink to="/offers">Открыть прайсы</NuxtLink></div>
    <div v-else>
      <NuxtLink to="/register">Создать кабинет</NuxtLink>
      <NuxtLink to="/login" class="login">Войти</NuxtLink>
    </div>
    <aside>Прогнозы по регионам работают в деморежиме на расчётных и сгенерированных данных.</aside>
  </main>
</template>

<script setup lang="ts">
const auth = useAuthStore()
useHead({ title: 'AgroSeed AI — закупка семян' })
</script>

<style scoped>
.intro { max-width: 860px; padding: 10vh 6vw; margin: auto; color: #193d2e; }
strong { font-size: 1.25rem; }
h1 { margin: 3rem 0 1.5rem; font-size: clamp(2.2rem, 5vw, 4rem); line-height: 1.08; letter-spacing: -.035em; }
p { font-size: 1.25rem; color: #42584d; line-height: 1.55; }
div { display: flex; gap: .75rem; margin: 2rem 0 4rem; flex-wrap: wrap; }
a { padding: 1rem 1.4rem; background: #206241; color: white; text-decoration: none; font-weight: 600; border-radius: .55rem; }
.login { background: #e1ece5; color: #183f2c; }
aside { padding-top: 1rem; border-top: 1px solid #cddbd1; line-height: 1.5; }
</style>
