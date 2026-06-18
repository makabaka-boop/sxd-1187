<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">
        备餐计划管理
        <el-tag v-if="activeFilterTag" type="warning" size="small" style="margin-left: 10px;">
          {{ activeFilterTag }}
        </el-tag>
      </h2>
      <div>
        <el-button type="success" @click="handleExport">
          <el-icon><Download /></el-icon>
          导出计划
        </el-button>
        <el-button v-if="isAdmin" type="primary" @click="handleAdd">
          <el-icon><Plus /></el-icon>
          新建计划
        </el-button>
      </div>
    </div>

    <div class="filter-bar">
      <el-form :inline="true" :model="filters" @submit.prevent>
        <el-form-item label="门店" v-if="isAdmin">
          <el-select v-model="filters.store_id" placeholder="请选择门店" clearable style="width: 150px;">
            <el-option v-for="store in stores" :key="store.id" :label="store.name" :value="store.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="当前门店" v-if="!isAdmin && authStore.storeName">
          <el-tag type="primary" effect="light">{{ authStore.storeName }}</el-tag>
        </el-form-item>
        <el-form-item label="餐品">
          <el-select v-model="filters.meal_id" placeholder="请选择餐品" clearable style="width: 150px;">
            <el-option v-for="meal in meals" :key="meal.id" :label="meal.name" :value="meal.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="时段">
          <el-select v-model="filters.time_slot_id" placeholder="请选择时段" clearable style="width: 150px;">
            <el-option v-for="slot in timeSlots" :key="slot.id" :label="slot.name" :value="slot.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备餐人员">
          <el-select v-model="filters.preparer_id" placeholder="请选择人员" clearable style="width: 150px;">
            <el-option v-for="staff in preparers" :key="staff.id" :label="staff.name" :value="staff.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="复核人员" v-if="isAdmin">
          <el-select v-model="filters.reviewer_id" placeholder="请选择人员" clearable style="width: 150px;">
            <el-option v-for="staff in reviewers" :key="staff.id" :label="staff.name" :value="staff.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="请选择状态" clearable style="width: 150px;">
            <el-option v-for="item in STATUS_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="异常状态">
          <el-select v-model="filters.anomaly_status" placeholder="请选择异常状态" clearable style="width: 150px;">
            <el-option v-for="item in ANOMALY_STATUS_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="是否有异常">
          <el-select v-model="filters.has_anomaly" placeholder="全部" clearable style="width: 120px;">
            <el-option label="有异常" :value="true" />
            <el-option label="无异常" :value="false" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadData">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="resetFilters">
            <el-icon><RefreshRight /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="table-container">
      <el-table :data="tableData" border stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="plan_date" label="计划日期" width="120" />
        <el-table-column label="门店" width="140">
          <template #default="{ row }">
            {{ row.store?.name }}
          </template>
        </el-table-column>
        <el-table-column label="餐品" width="140">
          <template #default="{ row }">
            {{ row.meal?.name }}
          </template>
        </el-table-column>
        <el-table-column label="时段" width="120">
          <template #default="{ row }">
            {{ row.time_slot?.name }}
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="计划数量" width="100" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <span :class="['status-tag', STATUS_MAP[row.status]?.class]">
              {{ STATUS_MAP[row.status]?.label }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="异常状态" width="120">
          <template #default="{ row }">
            <el-tag :type="ANOMALY_STATUS_MAP[row.anomaly_status]?.tagType || 'info'" size="small">
              {{ ANOMALY_STATUS_MAP[row.anomaly_status]?.label || '无异常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="备餐人员" width="100">
          <template #default="{ row }">
            {{ row.preparer?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="复核人员" width="100">
          <template #default="{ row }">
            {{ row.reviewer?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="notes" label="备注" min-width="150" show-overflow-tooltip />
        <el-table-column label="操作" width="260" fixed="right" v-if="isAdmin">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="handleViewDetail(row)">详情</el-button>
            <el-button
              v-if="row.anomaly_status && row.anomaly_status !== 'none'"
              type="warning"
              size="small"
              link
              @click="handleViewAnomalies(row)"
            >
              异常记录
            </el-button>
            <el-button type="primary" size="small" link @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" size="small" link @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right" v-else>
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="handleViewDetail(row)">查看</el-button>
            <el-button
              v-if="row.anomaly_status && row.anomaly_status !== 'none'"
              type="warning"
              size="small"
              link
              @click="handleViewAnomalies(row)"
            >
              异常记录
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑计划' : '新建计划'" width="500px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="门店" prop="store_id">
          <el-select v-model="form.store_id" placeholder="请选择门店" style="width: 100%;">
            <el-option v-for="store in stores" :key="store.id" :label="store.name" :value="store.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="餐品" prop="meal_id">
          <el-select v-model="form.meal_id" placeholder="请选择餐品" style="width: 100%;">
            <el-option v-for="meal in meals" :key="meal.id" :label="meal.name" :value="meal.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="时段" prop="time_slot_id">
          <el-select v-model="form.time_slot_id" placeholder="请选择时段" style="width: 100%;">
            <el-option v-for="slot in timeSlots" :key="slot.id" :label="slot.name" :value="slot.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="计划日期" prop="plan_date">
          <el-date-picker v-model="form.plan_date" type="date" value-format="YYYY-MM-DD" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="计划数量" prop="quantity">
          <el-input-number v-model="form.quantity" :min="1" :max="1000" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="备餐人员" prop="preparer_id">
          <el-select v-model="form.preparer_id" placeholder="请选择备餐人员" clearable style="width: 100%;">
            <el-option v-for="staff in preparers" :key="staff.id" :label="staff.name" :value="staff.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.notes" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="计划详情" width="600px">
      <el-descriptions :column="2" border v-if="currentPlan">
        <el-descriptions-item label="计划ID">{{ currentPlan.id }}</el-descriptions-item>
        <el-descriptions-item label="计划日期">{{ currentPlan.plan_date }}</el-descriptions-item>
        <el-descriptions-item label="门店">{{ currentPlan.store?.name }}</el-descriptions-item>
        <el-descriptions-item label="餐品">{{ currentPlan.meal?.name }}</el-descriptions-item>
        <el-descriptions-item label="时段">{{ currentPlan.time_slot?.name }}</el-descriptions-item>
        <el-descriptions-item label="计划数量">{{ currentPlan.quantity }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <span :class="['status-tag', STATUS_MAP[currentPlan.status]?.class]">
            {{ STATUS_MAP[currentPlan.status]?.label }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="异常状态">
          <el-tag :type="ANOMALY_STATUS_MAP[currentPlan.anomaly_status]?.tagType || 'info'" size="small">
            {{ ANOMALY_STATUS_MAP[currentPlan.anomaly_status]?.label || '无异常' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="备餐人员">{{ currentPlan.preparer?.name }}</el-descriptions-item>
        <el-descriptions-item label="复核人员">{{ currentPlan.reviewer?.name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="备料完成时间">{{ currentPlan.prepared_at || '-' }}</el-descriptions-item>
        <el-descriptions-item label="复核完成时间">{{ currentPlan.reviewed_at || '-' }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ currentPlan.notes || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <el-dialog v-model="anomalyDialogVisible" title="异常记录详情" width="900px">
      <div v-loading="planAnomaliesLoading">
        <el-table :data="planAnomalies" border stripe v-if="planAnomalies.length > 0">
          <el-table-column prop="id" label="异常ID" width="80" />
          <el-table-column label="异常类型" width="130">
            <template #default="{ row }">
              <el-tag :type="row.anomaly_type === 'missing_ingredient' || row.anomaly_type === 'review_failed' ? 'danger' : row.anomaly_type === 'quantity_deviation' ? 'warning' : 'primary'" size="small">
                {{ ANOMALY_TYPE_MAP[row.anomaly_type]?.label || row.anomaly_type }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="严重程度" width="90">
            <template #default="{ row }">
              <el-tag :type="SEVERITY_MAP[row.severity]?.tagType || 'info'" size="small">
                {{ SEVERITY_MAP[row.severity]?.label || '中' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="处理状态" width="90">
            <template #default="{ row }">
              <el-tag :type="HANDLING_STATUS_MAP[row.handling_status]?.tagType || 'info'" size="small">
                {{ HANDLING_STATUS_MAP[row.handling_status]?.label || row.handling_status }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="plan_quantity" label="计划数量" width="90" />
          <el-table-column prop="actual_quantity" label="实际数量" width="90" />
          <el-table-column prop="final_quantity" label="最终数量" width="90" />
          <el-table-column label="异常原因" min-width="180" show-overflow-tooltip>
            <template #default="{ row }">
              {{ row.anomaly_reason }}
            </template>
          </el-table-column>
          <el-table-column label="处理说明" min-width="150" show-overflow-tooltip>
            <template #default="{ row }">
              {{ row.handling_notes || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="复核判定" min-width="150" show-overflow-tooltip>
            <template #default="{ row }">
              {{ row.review_verdict || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="缺料配料" min-width="120" show-overflow-tooltip>
            <template #default="{ row }">
              {{ row.missing_ingredients || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="上报人" width="80">
            <template #default="{ row }">
              {{ row.reporter?.name || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="处理人" width="80">
            <template #default="{ row }">
              {{ row.handler?.name || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="关闭人" width="80">
            <template #default="{ row }">
              {{ row.closer?.name || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="创建时间" width="160">
            <template #default="{ row }">
              {{ row.created_at }}
            </template>
          </el-table-column>
        </el-table>
        <el-empty v-else description="该计划暂无异常记录" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import { STATUS_MAP, STATUS_OPTIONS, ANOMALY_STATUS_MAP, ANOMALY_STATUS_OPTIONS,
  ANOMALY_TYPE_MAP, HANDLING_STATUS_MAP, SEVERITY_MAP } from '@/utils/constants'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()
const isAdmin = computed(() => authStore.role === 'admin')

const loading = ref(false)
const tableData = ref([])
const stores = ref([])
const meals = ref([])
const timeSlots = ref([])
const preparers = ref([])
const reviewers = ref([])
const dialogVisible = ref(false)
const detailDialogVisible = ref(false)
const anomalyDialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)
const dateRange = ref([])
const currentPlan = ref(null)
const planAnomalies = ref([])
const planAnomaliesLoading = ref(false)

const filters = reactive({
  store_id: null,
  meal_id: null,
  time_slot_id: null,
  preparer_id: null,
  reviewer_id: null,
  status: null,
  anomaly_status: null,
  has_anomaly: null,
  anomaly_handling_status: null
})

const form = reactive({
  id: null,
  store_id: null,
  meal_id: null,
  time_slot_id: null,
  plan_date: '',
  quantity: 10,
  preparer_id: null,
  notes: ''
})

const rules = {
  store_id: [{ required: true, message: '请选择门店', trigger: 'change' }],
  meal_id: [{ required: true, message: '请选择餐品', trigger: 'change' }],
  time_slot_id: [{ required: true, message: '请选择时段', trigger: 'change' }],
  plan_date: [{ required: true, message: '请选择日期', trigger: 'change' }],
  quantity: [{ required: true, message: '请输入数量', trigger: 'blur' }]
}

const loadOptions = async () => {
  const [storesRes, mealsRes, slotsRes, preparersRes, reviewersRes] = await Promise.all([
    api.getStores(),
    api.getMeals(),
    api.getTimeSlots(),
    api.getStaff({ role: 'preparer' }),
    api.getStaff({ role: 'reviewer' })
  ])
  stores.value = storesRes.filter(s => s.is_active)
  meals.value = mealsRes.filter(m => m.is_active)
  timeSlots.value = slotsRes.filter(s => s.is_active)
  preparers.value = preparersRes.filter(s => s.is_active)
  reviewers.value = reviewersRes.filter(s => s.is_active)
}

const loadData = async () => {
  loading.value = true
  try {
    const params = { ...filters }
    if (!isAdmin.value && authStore.storeId) {
      params.store_id = authStore.storeId
    }
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    const res = await api.getMealPlans(params)
    tableData.value = res
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

const resetFilters = () => {
  filters.store_id = null
  filters.meal_id = null
  filters.time_slot_id = null
  filters.preparer_id = null
  filters.reviewer_id = null
  filters.status = null
  filters.anomaly_status = null
  filters.has_anomaly = null
  filters.anomaly_handling_status = null
  dateRange.value = []
  loadData()
}

const handleAdd = () => {
  isEdit.value = false
  Object.assign(form, {
    id: null,
    store_id: null,
    meal_id: null,
    time_slot_id: null,
    plan_date: '',
    quantity: 10,
    preparer_id: null,
    notes: ''
  })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  isEdit.value = true
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleViewDetail = async (row) => {
  currentPlan.value = await api.getMealPlan(row.id)
  detailDialogVisible.value = true
}

const handleViewAnomalies = async (row) => {
  planAnomaliesLoading.value = true
  anomalyDialogVisible.value = true
  try {
    planAnomalies.value = await api.getAnomalyRecords({ meal_plan_id: row.id })
  } catch (error) {
    ElMessage.error('加载异常记录失败')
    planAnomalies.value = []
  } finally {
    planAnomaliesLoading.value = false
  }
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (valid) {
      try {
        if (isEdit.value) {
          await api.updateMealPlan(form.id, form)
          ElMessage.success('更新成功')
        } else {
          await api.createMealPlan(form)
          ElMessage.success('创建成功')
        }
        dialogVisible.value = false
        loadData()
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || '操作失败')
      }
    }
  })
}

const handleDelete = (row) => {
  ElMessageBox.confirm('确定要删除该计划吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    await api.deleteMealPlan(row.id)
    ElMessage.success('删除成功')
    loadData()
  }).catch(() => {})
}

const handleExport = () => {
  const params = {}
  if (filters.store_id) params.store_id = filters.store_id
  if (filters.meal_id) params.meal_id = filters.meal_id
  if (filters.time_slot_id) params.time_slot_id = filters.time_slot_id
  if (filters.preparer_id) params.preparer_id = filters.preparer_id
  if (filters.reviewer_id) params.reviewer_id = filters.reviewer_id
  if (filters.status) params.status = filters.status
  if (filters.anomaly_status) params.anomaly_status = filters.anomaly_status
  if (filters.has_anomaly !== null) params.has_anomaly = filters.has_anomaly
  if (filters.anomaly_handling_status) params.anomaly_handling_status = filters.anomaly_handling_status
  if (dateRange.value && dateRange.value.length === 2) {
    params.start_date = dateRange.value[0]
    params.end_date = dateRange.value[1]
  }
  api.exportMealPlans(params)
}

const activeFilterTag = computed(() => {
  const tags = []
  if (route.query.has_anomaly === 'true') {
    const status = route.query.anomaly_handling_status
    if (status === 'pending') {
      tags.push('待处理异常')
    } else if (status === 'closed') {
      tags.push('已关闭异常')
    } else {
      tags.push('有异常')
    }
  }
  return tags.join(' + ')
})

onMounted(() => {
  loadOptions()
  if (!isAdmin.value && authStore.storeId) {
    filters.store_id = authStore.storeId
  }
  if (route.query.has_anomaly === 'true') {
    filters.has_anomaly = true
    if (route.query.anomaly_handling_status) {
      filters.anomaly_handling_status = route.query.anomaly_handling_status
    }
  }
  loadData()
})
</script>
