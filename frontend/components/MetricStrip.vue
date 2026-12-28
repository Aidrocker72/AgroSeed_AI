<template>
  <div class="metrics">
    <article v-for="metric in metrics" :key="metric.label" class="card">
      <span><component :is="metric.icon" /></span>
      <div><p>{{ metric.label }}</p><strong>{{ metric.value }}</strong></div>
    </article>
  </div>
</template>
<script setup lang="ts">
import type { Component } from 'vue'
defineProps<{metrics: {label:string; value:string | number; icon:Component}[]}>()
</script>
<style scoped>
.metrics { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:18px; margin-bottom:22px }
article { display:flex; gap:16px; align-items:center; padding:22px }
span { background:#e8f4dc; color:#48723c; border-radius:14px; display:grid; place-items:center; width:48px; height:48px; flex:none }
article:nth-child(2) span { color:#996322; background:#fff0d6 }
article:nth-child(3) span { color:#246656; background:#def1eb }
svg.lucide { width:23px; height:23px }
p { font-size:13px; font-weight:600 }
strong { font-size:clamp(20px,1.9vw,30px); letter-spacing:-.04em; font-variant-numeric:tabular-nums; overflow-wrap:anywhere }
@media(max-width:1120px) { article { padding:17px; gap:10px } span { width:36px; height:36px; border-radius:10px } }
@media(max-width:700px) {
  .metrics { gap:8px; margin-bottom:16px }
  article { display:block; padding:12px 9px; border-radius:13px }
  p { min-height:2.7em; font-size:clamp(10px,2.7vw,12px); line-height:1.35; margin:9px 0 3px }
  span { width:30px; height:30px; border-radius:9px }
  svg.lucide { width:17px; height:17px }
  strong { font-size:18px }
}
</style>
