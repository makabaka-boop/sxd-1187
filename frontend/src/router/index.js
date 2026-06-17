import { createRouter, createWebHistory } from 'vue-router'
import Layout from '@/views/Layout.vue'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '身份选择', requiresAuth: false }
  },
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '首页看板', icon: 'Odometer', menuKey: 'dashboard' }
      },
      {
        path: 'meal-plans',
        name: 'MealPlans',
        component: () => import('@/views/MealPlans.vue'),
        meta: { title: '备餐计划', icon: 'List', menuKey: 'meal-plans' }
      },
      {
        path: 'preparation',
        name: 'Preparation',
        component: () => import('@/views/Preparation.vue'),
        meta: { title: '备餐操作', icon: 'Food', menuKey: 'preparation' }
      },
      {
        path: 'review',
        name: 'Review',
        component: () => import('@/views/Review.vue'),
        meta: { title: '复核管理', icon: 'Check', menuKey: 'review' }
      },
      {
        path: 'admin',
        name: 'Admin',
        redirect: '/admin/stores',
        meta: { title: '系统管理', icon: 'Setting', menuKey: 'admin' },
        children: [
          {
            path: 'stores',
            name: 'Stores',
            component: () => import('@/views/admin/Stores.vue'),
            meta: { title: '门店管理', icon: 'Shop', menuKey: 'admin' }
          },
          {
            path: 'meals',
            name: 'Meals',
            component: () => import('@/views/admin/Meals.vue'),
            meta: { title: '餐品管理', icon: 'Dish', menuKey: 'admin' }
          },
          {
            path: 'ingredients',
            name: 'Ingredients',
            component: () => import('@/views/admin/Ingredients.vue'),
            meta: { title: '配料包管理', icon: 'Box', menuKey: 'admin' }
          },
          {
            path: 'time-slots',
            name: 'TimeSlots',
            component: () => import('@/views/admin/TimeSlots.vue'),
            meta: { title: '时段管理', icon: 'Clock', menuKey: 'admin' }
          },
          {
            path: 'staff',
            name: 'Staff',
            component: () => import('@/views/admin/Staff.vue'),
            meta: { title: '人员管理', icon: 'User', menuKey: 'admin' }
          }
        ]
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth)

  if (requiresAuth && !authStore.isLoggedIn) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }

  if (to.path === '/login' && authStore.isLoggedIn) {
    next(authStore.defaultRoute)
    return
  }

  if (to.path === '/' || to.path === '') {
    if (authStore.isLoggedIn) {
      next(authStore.defaultRoute)
      return
    }
    next('/login')
    return
  }

  if (requiresAuth && authStore.isLoggedIn) {
    const menuKey = to.meta.menuKey
    if (menuKey && !authStore.visibleMenus.includes(menuKey)) {
      next(authStore.defaultRoute)
      return
    }
  }

  next()
})

export default router
