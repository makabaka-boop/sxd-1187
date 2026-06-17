import axios from 'axios'

const request = axios.create({
  baseURL: '/api',
  timeout: 10000
})

request.interceptors.request.use(
  config => {
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => Promise.reject(error)
)

request.interceptors.response.use(
  response => response.data,
  error => {
    console.error('API Error:', error)
    if (error.response?.status === 401) {
      localStorage.removeItem('auth_token')
      localStorage.removeItem('auth_user')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export const api = {
  login: (staffId) => request.post('/auth/login', { staff_id: staffId }),
  logout: () => request.post('/auth/logout'),
  getMe: () => request.get('/auth/me'),
  getStaffList: () => request.get('/auth/staff/list'),
  health: () => request.get('/health'),
  
  getStores: () => request.get('/stores'),
  createStore: (data) => request.post('/stores', data),
  updateStore: (id, data) => request.put(`/stores/${id}`, data),
  deleteStore: (id) => request.delete(`/stores/${id}`),
  
  getMeals: () => request.get('/meals'),
  createMeal: (data) => request.post('/meals', data),
  updateMeal: (id, data) => request.put(`/meals/${id}`, data),
  deleteMeal: (id) => request.delete(`/meals/${id}`),
  
  getIngredientPackages: (mealId) => request.get('/ingredient-packages', { params: { meal_id: mealId } }),
  createIngredientPackage: (data) => request.post('/ingredient-packages', data),
  updateIngredientPackage: (id, data) => request.put(`/ingredient-packages/${id}`, data),
  deleteIngredientPackage: (id) => request.delete(`/ingredient-packages/${id}`),
  
  getTimeSlots: () => request.get('/time-slots'),
  createTimeSlot: (data) => request.post('/time-slots', data),
  updateTimeSlot: (id, data) => request.put(`/time-slots/${id}`, data),
  deleteTimeSlot: (id) => request.delete(`/time-slots/${id}`),
  
  getStaff: (params) => request.get('/staff', { params }),
  createStaff: (data) => request.post('/staff', data),
  updateStaff: (id, data) => request.put(`/staff/${id}`, data),
  deleteStaff: (id) => request.delete(`/staff/${id}`),
  
  getMealPlans: (params) => request.get('/meal-plans', { params }),
  getMealPlan: (id) => request.get(`/meal-plans/${id}`),
  createMealPlan: (data) => request.post('/meal-plans', data),
  updateMealPlan: (id, data) => request.put(`/meal-plans/${id}`, data),
  deleteMealPlan: (id) => request.delete(`/meal-plans/${id}`),
  
  startPrepare: (id) => request.post(`/meal-plans/${id}/start-prepare`),
  finishPrepare: (id, data) => request.post(`/meal-plans/${id}/finish-prepare`, data),
  confirmReplacement: (id) => request.post(`/meal-plans/${id}/confirm-replacement`),
  reviewPlan: (id, data) => request.post(`/meal-plans/${id}/review`, data),
  completePlan: (id) => request.post(`/meal-plans/${id}/complete`),
  
  getDashboardStats: () => request.get('/dashboard/stats'),
  getMissingDistribution: () => request.get('/dashboard/missing-distribution'),
  getTimeslotPressure: () => request.get('/dashboard/timeslot-pressure'),
  getReviewRate: () => request.get('/dashboard/review-rate'),
  getAnomalies: () => request.get('/dashboard/anomalies'),
  getAnomalyMealDistribution: (days = 7) => request.get('/dashboard/anomaly-meal-distribution', { params: { days } }),
  getAnomalyTypeDistribution: (days = 7) => request.get('/dashboard/anomaly-type-distribution', { params: { days } }),

  getAnomalyRecords: (params) => request.get('/anomaly-records', { params }),
  getAnomalyRecord: (id) => request.get(`/anomaly-records/${id}`),
  createAnomalyRecord: (data) => request.post('/anomaly-records', data),
  handleAnomaly: (id, data) => request.put(`/anomaly-records/${id}/handle`, data),
  closeAnomaly: (id, data) => request.put(`/anomaly-records/${id}/close`, data),
  getAnomaliesByMeal: (mealId, params) => request.get(`/anomaly-records/meal/${mealId}`, { params }),
  getAnomaliesByIngredientPackage: (packageId, params) => request.get(`/anomaly-records/ingredient-package/${packageId}`, { params }),
  getAnomalyStatsSummary: () => request.get('/anomaly-records/stats/summary'),
  
  exportMealPlans: (params) => {
    const query = new URLSearchParams(params).toString()
    window.open(`/api/export/meal-plans?${query}`, '_blank')
  }
}
