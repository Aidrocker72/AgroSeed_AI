<template>
  <NuxtLink class="brand" :to="to"><img src="/mark.svg" width="36" height="36" alt="">AgroSeed <span>AI</span></NuxtLink>
</template>
<script setup lang="ts">
withDefaults(defineProps<{ to?: string }>(), { to: '/' })
</script>
<style scoped>
.brand { display:inline-flex; align-items:center; font-size:22px; line-height:1; font-weight:800; letter-spacing:-1px; color:inherit; text-decoration:none; white-space:nowrap; }
img { margin-right:10px; }
span { margin-left:5px; font-weight:550; }
</style>
