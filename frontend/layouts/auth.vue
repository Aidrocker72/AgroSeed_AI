<template>
  <main class="auth-shell">
    <div class="auth-content">
      <Brand />
      <slot />
    </div>
    <div class="scenery" aria-hidden="true">
      <div>AgroSeed AI</div>
      <h1>Прайсы, история цен<br>и расчёт закупки<br>в одном кабинете.</h1>
    </div>
  </main>
</template>

<style>
.auth-shell { display:grid; grid-template-columns:1fr 1fr; min-height:100dvh; background:white; padding:20px }
.auth-content { margin:auto; padding:28px 20px; width:min(440px,100%) }
.auth-content .brand { margin-bottom:42px }
.auth-content h2 { font-size:32px; margin-bottom:24px }
.auth-content .form-group { margin:16px 0 }
.auth-content input:not([type=checkbox],[type=file]) { min-height:48px }
.auth-content button { width:100%; min-height:48px; margin:8px 0 16px }
.auth-content p { font-size:14px; text-align:center }
.auth-content p a { font-weight:700 }
.scenery { background:linear-gradient(#e7efdd 25%,transparent 56%),url(/valley.svg) 84% bottom / auto 71% no-repeat,#e7efdd; border-radius:24px; padding:clamp(36px,5vw,110px); color:var(--pine) }
.scenery div { font-size:13px; font-weight:750; text-transform:uppercase; letter-spacing:.14em; margin-bottom:22px }
.scenery h1 { font-size:clamp(32px,3.55vw,72px); line-height:1.1; letter-spacing:-.055em }
@media(max-width:800px) {
  .auth-shell { display:block; padding:0 }
  .auth-content { padding:40px 24px }
  .scenery { display:none }
}
</style>
