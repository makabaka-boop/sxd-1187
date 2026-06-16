import { createRouter, createWebHistory } from 'vue-router'
import Layout from '@/views/Layout.vue'

const routes = [
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '首页看板', icon: 'Odometer' }
      },
      {
        path: 'meal-plans',
        name: 'MealPlans',
        component: () => import('@/views/MealPlans.vue'),
        meta: { title: '备餐计划', icon: 'List' }
      },
      {
        path: 'preparation',
        name: 'Preparation',
        component: () => import('@/views/Preparation.vue'),
        meta: { title: '备餐操作', icon: 'Food' }
      },
      {
        path: 'review',
        name: 'Review',
        component: () => import('@/views/Review.vue'),
        meta: { title: '复核管理', icon: 'Check' }
      },
      {
        path: 'admin',
        name: 'Admin',
        redirect: '/admin/stores',
        meta: { title: '系统管理', icon: 'Setting' },
        children: [
          {
            path: 'stores',
            name: 'Stores',
            component: () => import('@/views/admin/Stores.vue'),
            meta: { title: '门店管理', icon: 'Shop' }
          },
          {
            path: 'meals',
            name: 'Meals',
            component: () => import('@/views/admin/Meals.vue'),
            meta: { title: '餐品管理', icon: 'Dish' }
          },
          {
            path: 'ingredients',
            name: 'Ingredients',
            component: () => import('@/views/admin/Ingredients.vue'),
            meta: { title: '配料包管理', icon: 'Box' }
          },
          {
            path: 'time-slots',
            name: 'TimeSlots',
            component: () => import('@/views/admin/TimeSlots.vue'),
            meta: { title: '时段管理', icon: 'Clock' }
          },
          {
            path: 'staff',
            name: 'Staff',
            component: () => import('@/views/admin/Staff.vue'),
            meta: { title: '人员管理', icon: 'User' }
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

export default router
