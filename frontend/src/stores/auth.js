import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/api'
import { ROLE_MAP } from '@/utils/constants'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('auth_token') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('auth_user') || 'null'))

  const isLoggedIn = computed(() => !!token.value && !!userInfo.value)
  const user = computed(() => userInfo.value)
  const role = computed(() => userInfo.value?.staff?.role || '')
  const roleName = computed(() => {
    const r = userInfo.value?.staff?.role
    return ROLE_MAP[r] || r || ''
  })
  const userName = computed(() => userInfo.value?.staff?.name || '')
  const storeName = computed(() => userInfo.value?.staff?.store?.name || '')
  const storeId = computed(() => userInfo.value?.staff?.store_id || null)

  const defaultRoute = computed(() => {
    switch (role.value) {
      case 'preparer':
        return '/preparation'
      case 'reviewer':
        return '/review'
      case 'admin':
      default:
        return '/dashboard'
    }
  })

  const visibleMenus = computed(() => {
    const r = role.value
    if (r === 'admin') {
      return ['dashboard', 'meal-plans', 'preparation', 'review', 'admin']
    } else if (r === 'preparer') {
      return ['preparation', 'meal-plans']
    } else if (r === 'reviewer') {
      return ['review', 'meal-plans']
    }
    return ['dashboard']
  })

  async function login(staffId) {
    const res = await api.login(staffId)
    token.value = res.token
    userInfo.value = res
    localStorage.setItem('auth_token', res.token)
    localStorage.setItem('auth_user', JSON.stringify(res))
    return res
  }

  async function logout() {
    try {
      await api.logout()
    } catch (e) {
      // ignore
    }
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('auth_token')
    localStorage.removeItem('auth_user')
  }

  async function fetchMe() {
    try {
      const res = await api.getMe()
      userInfo.value = { ...userInfo.value, ...res }
      localStorage.setItem('auth_user', JSON.stringify(userInfo.value))
      return res
    } catch (e) {
      if (e.response?.status === 401) {
        logout()
      }
      throw e
    }
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    user,
    role,
    roleName,
    userName,
    storeName,
    storeId,
    defaultRoute,
    visibleMenus,
    login,
    logout,
    fetchMe
  }
})
