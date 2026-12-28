<template>
  <div class="page-head">
    <div><h1>Журнал доступа</h1><p>Последние 50 изменений по всем компаниям. Время указано для вашего часового пояса.</p></div>
    <NuxtLink class="btn secondary" to="/admin"><Building2 />Компании</NuxtLink>
  </div>
  <div class="card"><AccessHistory /></div>
</template>
<script setup lang="ts">
import { Building2 } from '@lucide/vue'
definePageMeta({ middleware:'auth' })
</script>
