<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">复核管理</h2>
      <el-button type="primary" @click="loadData">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <el-row :gutter="20" style="margin-bottom: 20px;">
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">待复核</span>
          </div>
          <div class="card-value" style="color: #f56c6c;">{{ stats.pending }}</div>
          <div class="card-subtitle">当前筛选待复核任务</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">已复核</span>
          </div>
          <div class="card-value" style="color: #67c23a;">{{ stats.approved }}</div>
          <div class="card-subtitle">当前筛选可出品+已结束</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">已退回</span>
          </div>
          <div class="card-value" style="color: #e6a23c;">{{ stats.rejected }}</div>
          <div class="card-subtitle">当前筛选需补配任务</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">可出品</span>
          </div>
          <div class="card-value" style="color: #409eff;">{{ stats.ready }}</div>
          <div class="card-subtitle">当前筛选可出品任务</div>
        </div>
      </el-col>
    </el-row>

    <div class="filter-bar">
      <el-form :inline="true" :model="filters" @submit.prevent>
        <el-form-item label="门店" v-if="!isReviewerRole">
          <el-select v-model="filters.store_id" placeholder="请选择门店" clearable style="width: 150px;">
            <el-option v-for="store in stores" :key="store.id" :label="store.name" :value="store.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="当前门店" v-if="isReviewerRole && authStore.storeName">
          <el-tag type="warning" effect="light">{{ authStore.storeName }}</el-tag>
        </el-form-item>
        <el-form-item label="时段">
          <el-select v-model="filters.time_slot_id" placeholder="请选择时段" clearable style="width: 150px;">
            <el-option v-for="slot in timeSlots" :key="slot.id" :label="slot.name" :value="slot.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="任务类型" v-if="isReviewerRole">
          <el-radio-group v-model="taskTypeFilter" @change="handleTaskTypeChange">
            <el-radio-button value="all">全部任务</el-radio-button>
            <el-radio-button value="reviewing">待复核</el-radio-button>
            <el-radio-button value="ready">可出品</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="我的复核" v-if="isReviewerRole">
          <el-switch v-model="onlyMine" @change="loadData" active-text="只看我处理" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadData">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="table-container">
      <el-table :data="tableData" border stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="plan_date" label="计划日期" width="120" />
        <el-table-column label="门店" width="140" v-if="!isReviewerRole">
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
        <el-table-column label="复核人员" width="100" v-if="!isReviewerRole">
          <template #default="{ row }">
            {{ row.reviewer?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="prepared_at" label="备料完成时间" width="180" />
        <el-table-column label="操作" width="400" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.anomaly_status && row.anomaly_status !== 'none'"
              type="warning"
              size="small"
              @click="handleViewAnomalies(row)"
            >
              <el-icon><Warning /></el-icon>
              异常记录
            </el-button>
            <el-button 
              v-if="row.status === 'reviewing'"
              type="success" 
              size="small" 
              @click="handleReview(row, true)"
            >
              <el-icon><CircleCheck /></el-icon>
              通过
            </el-button>
            <el-button 
              v-if="row.status === 'reviewing'"
              type="danger" 
              size="small" 
              @click="handleReview(row, false)"
            >
              <el-icon><Close /></el-icon>
              退回
            </el-button>
            <el-button 
              v-if="row.status === 'ready'"
              type="primary" 
              size="small" 
              @click="handleComplete(row)"
            >
              <el-icon><Check /></el-icon>
              结束出品
            </el-button>
            <el-button 
              type="info" 
              size="small" 
              @click="handleViewDetail(row)"
            >
              <el-icon><View /></el-icon>
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="reviewDialogVisible" title="复核处理" width="500px">
      <el-form :model="reviewForm" label-width="100px">
        <el-form-item label="复核操作">
          <el-tag :type="reviewForm.is_approved ? 'success' : 'danger'" size="large">
            {{ reviewForm.is_approved ? '✓ 通过' : '✗ 退回' }}
          </el-tag>
          <span style="margin-left: 10px; color: #909399; font-size: 12px;">
            ({{ reviewForm.is_approved ? '将标记为可出品状态' : '将标记为需补配状态' }})
          </span>
        </el-form-item>
        <el-form-item label="最终数量">
          <el-input-number v-model="reviewForm.final_quantity" :min="0" :max="1000" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="问题说明">
          <el-input 
            v-model="reviewForm.issues_found" 
            type="textarea" 
            :rows="3" 
            placeholder="请说明发现的问题"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviewDialogVisible = false">取消</el-button>
        <el-button :type="reviewForm.is_approved ? 'success' : 'danger'" @click="submitReview">
          {{ reviewForm.is_approved ? '确认通过' : '确认退回' }}
        </el-button>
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import { STATUS_MAP, ANOMALY_STATUS_MAP, ANOMALY_TYPE_MAP, HANDLING_STATUS_MAP, SEVERITY_MAP } from '@/utils/constants'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const isReviewerRole = computed(() => authStore.role === 'reviewer')

const loading = ref(false)
const tableData = ref([])
const stores = ref([])
const timeSlots = ref([])
const reviewDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const anomalyDialogVisible = ref(false)
const planAnomalies = ref([])
const planAnomaliesLoading = ref(false)
const currentPlanId = ref(null)
const currentPlan = ref(null)
const taskTypeFilter = ref('all')
const onlyMine = ref(false)

const filters = reactive({
  store_id: null,
  time_slot_id: null,
  status: null
})

const reviewForm = reactive({
  meal_plan_id: null,
  final_quantity: 0,
  issues_found: '',
  is_approved: false
})

const stats = computed(() => {
  const data = tableData.value
  return {
    pending: data.filter(d => d.status === 'reviewing').length,
    approved: data.filter(d => d.status === 'ready' || d.status === 'completed').length,
    rejected: data.filter(d => d.status === 'replenishment').length,
    ready: data.filter(d => d.status === 'ready').length
  }
})

const handleTaskTypeChange = (val) => {
  if (val === 'all') {
    filters.status = null
  } else {
    filters.status = val
  }
  loadData()
}

const loadOptions = async () => {
  const [storesRes, slotsRes] = await Promise.all([
    api.getStores(),
    api.getTimeSlots()
  ])
  stores.value = storesRes.filter(s => s.is_active)
  timeSlots.value = slotsRes.filter(s => s.is_active)
}

const loadData = async () => {
  loading.value = true
  try {
    const params = { ...filters }
    if (isReviewerRole.value) {
      if (authStore.storeId) {
        params.store_id = authStore.storeId
      }
      if (filters.status) {
        params.status = filters.status
      } else {
        params.statuses = ['reviewing', 'replenishment', 'ready', 'completed'].join(',')
      }
    }
    if (onlyMine.value) {
      params.my_review = true
    }
    const res = await api.getMealPlans(params)
    tableData.value = res
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '加载数据失败')
  } finally {
    loading.value = false
  }
}

const handleReview = async (row, isApproved) => {
  currentPlanId.value = row.id
  Object.assign(reviewForm, {
    meal_plan_id: row.id,
    final_quantity: row.quantity,
    issues_found: '',
    is_approved: isApproved
  })
  reviewDialogVisible.value = true
}

const submitReview = async () => {
  try {
    const result = await api.reviewPlan(currentPlanId.value, reviewForm)
    let msg = reviewForm.is_approved ? '复核通过' : '已退回'
    const extraMsgs = []
    if (result.anomalies_closed && result.anomalies_closed.length > 0) {
      extraMsgs.push(`已自动归档 ${result.anomalies_closed.length} 条异常记录`)
    }
    if (result.anomalies_created && result.anomalies_created.length > 0) {
      extraMsgs.push(`创建了 ${result.anomalies_created.length} 条复核异常记录`)
    }
    if (extraMsgs.length > 0) {
      msg += `，${extraMsgs.join('，')}`
    }
    ElMessage.success(msg)
    reviewDialogVisible.value = false
    loadData()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '操作失败')
  }
}

const handleComplete = async (row) => {
  ElMessageBox.confirm('确定要结束该计划吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    await api.completePlan(row.id)
    ElMessage.success('计划已结束')
    loadData()
  }).catch(() => {})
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

onMounted(() => {
  loadOptions()
  if (isReviewerRole.value && authStore.storeId) {
    filters.store_id = authStore.storeId
  }
  loadData()
})
</script>
