<template>
 <div class="login-container">
    <div class="login-form">
      <h2>Вход в систему</h2>
      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label for="email">Электронная почта</label>
          <input 
            type="email" 
            id="email" 
            v-model="email" 
            required 
            placeholder="name@example.ru"
          />
        </div>
        <div class="form-group">
          <label for="password">Пароль</label>
          <input 
            type="password" 
            id="password" 
            v-model="password" 
            required 
            placeholder="Введите ваш пароль"
          />
        </div>
        <button type="submit" :disabled="loading" class="login-btn">
          {{ loading ? 'Вход...' : 'Войти' }}
        </button>
      </form>
      <p class="register-link">
        Нет аккаунта? <NuxtLink to="/register">Зарегистрироваться</NuxtLink>
      </p>
      <div v-if="error" class="error-message">
        {{ error }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
definePageMeta({
  layout: 'auth'
})

useHead({ title: 'Вход · AgroSeed AI' })
const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

const authStore = useAuthStore()
const router = useRouter()

const handleLogin = async () => {
  loading.value = true
  error.value = ''
  
  try {
    const account = await authStore.login(email.value, password.value)
    await router.push(account.is_admin ? '/admin' : '/offers')
  } catch (err: any) {
    error.value = err.status === 401 ? 'Проверьте почту и пароль' : err.status === 400 ? 'Эта почта уже зарегистрирована' : 'Ошибка входа'
  } finally {
    loading.value = false
  }
}
</script>
