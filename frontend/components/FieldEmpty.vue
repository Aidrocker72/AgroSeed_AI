<template>
  <section class="blank">
    <div><h2>{{ title }}</h2><p>{{ text }}</p><slot /></div>
  </section>
</template>
<script setup lang="ts">
defineProps<{ title:string; text:string }>()
</script>
<style scoped>
.blank { min-height:300px; border-radius:20px; overflow:hidden; background:linear-gradient(90deg,#ebf1df 25%,#ebf1dfe8 39%,transparent 68%),url(/valley.svg) right bottom / auto 100% no-repeat,#ebf1df; padding:42px; display:flex; align-items:center }
.blank div { width:45% }
h2 { font-size:clamp(23px,2vw,30px) }
p { margin:12px 0 20px; color:#415944; font-size:14px; max-width:365px }
@media(max-width:720px) {
  .blank { padding:24px 20px 165px; background:linear-gradient(to top,transparent 135px,#ebf1df 205px),url(/valley.svg) 83% bottom / auto 205px no-repeat,#ebf1df }
  .blank div { width:100% }
  p { margin-bottom:15px }
}
</style>
