<template>
  <div class="register-container">
    <div class="register-form">
      <h2>Регистрация</h2>
      <form @submit.prevent="handleRegister">
        <div class="form-group">
          <label for="name">Компания или хозяйство</label>
          <input 
            type="text" 
            id="name" 
            v-model.trim="name" required maxlength="150"
            placeholder="Название хозяйства"
          />
        </div>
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
        <div class="form-group">
          <label for="confirmPassword">Подтвердите пароль</label>
          <input 
            type="password" 
            id="confirmPassword" 
            v-model="confirmPassword" 
            required 
            placeholder="Подтвердите ваш пароль"
          />
        </div>
        <button type="submit" :disabled="loading" class="register-btn">
          {{ loading ? 'Регистрация...' : 'Зарегистрироваться' }}
        </button>
      </form>
      <p class="login-link">
        Уже есть аккаунт? <NuxtLink to="/login">Войти</NuxtLink>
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

const name = ref('')
useHead({ title: 'Регистрация · AgroSeed AI' })
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const error = ref('')

const authStore = useAuthStore()
const router = useRouter()

const handleRegister = async () => {
  if (password.value !== confirmPassword.value) {
    error.value = 'Пароли не совпадают'
    return
  }
  
  loading.value = true
 error.value = ''
  
  try {
    await authStore.register(email.value, password.value, name.value)
    await router.push('/login')
  } catch (err: any) {
    error.value = err.status === 401 ? 'Проверьте почту и пароль' : err.status === 400 ? 'Эта почта уже зарегистрирована' : 'Ошибка регистрации'
  } finally {
    loading.value = false
  }
}
</script>
