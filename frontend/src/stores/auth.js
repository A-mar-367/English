import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { getMeApi, loginApi, registerApi } from '@/api/auth'
import { TOKEN_KEY } from '@/api/client'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const user = ref(null)
  const initialized = ref(false)

  const isAuthenticated = computed(() => Boolean(token.value && user.value))
  const isAdmin = computed(() => user.value?.role === 'admin')

  function setSession(accessToken, userProfile) {
    token.value = accessToken
    user.value = userProfile
    localStorage.setItem(TOKEN_KEY, accessToken)
    initialized.value = true
  }

  function clearSession() {
    token.value = ''
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
  }

  async function hydrate() {
    if (initialized.value) return
    if (!token.value) {
      initialized.value = true
      return
    }
    try {
      user.value = await getMeApi()
    } catch {
      clearSession()
    } finally {
      initialized.value = true
    }
  }

  async function login(username, password) {
    const res = await loginApi({ username, password })
    setSession(res.access_token, res.user)
    return res.user
  }

  async function register(username, display_name, password) {
    const res = await registerApi({ username, display_name, password })
    setSession(res.access_token, res.user)
    return res.user
  }

  async function refreshMe() {
    if (!token.value) return null
    user.value = await getMeApi()
    return user.value
  }

  function logout() {
    clearSession()
  }

  return {
    token,
    user,
    initialized,
    isAuthenticated,
    isAdmin,
    hydrate,
    login,
    register,
    refreshMe,
    logout
  }
})
