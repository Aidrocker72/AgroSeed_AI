export default defineNuxtRouteMiddleware(async to => {
  const auth = useAuthStore()
  if (!auth.token) return navigateTo('/login')
  // Only the browser has the configured public API address. No private data is SSR-rendered.
  if (import.meta.server || (useNuxtApp().isHydrating && useNuxtApp().payload.serverRendered)) return
  const adminPage = to.path === '/admin' || to.path.startsWith('/admin/')
  const account = auth.user ?? await auth.fetchUser()
  if (!account) {
    if (adminPage) return navigateTo('/offers')
    return
  }
  if (account.is_admin && !adminPage) return navigateTo('/admin')
  if (!account.is_admin && adminPage) return navigateTo('/offers')
})
