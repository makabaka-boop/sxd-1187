<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">备餐操作</h2>
      <el-button type="primary" @click="loadData">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <el-row :gutter="20" style="margin-bottom: 20px;">
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">待备料</span>
          </div>
          <div class="card-value" style="color: #f56c6c;">{{ stats.pending }}</div>
          <div class="card-subtitle">当前筛选待备料任务</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">备料中</span>
          </div>
          <div class="card-value" style="color: #e6a23c;">{{ stats.preparing }}</div>
          <div class="card-subtitle">当前筛选备料中任务</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">需补配</span>
          </div>
          <div class="card-value" style="color: #f56c6c;">{{ stats.replenishment }}</div>
          <div class="card-subtitle">当前筛选需补配任务</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">已完成</span>
          </div>
          <div class="card-value" style="color: #67c23a;">{{ stats.done }}</div>
          <div class="card-subtitle">当前筛选已提交复核任务</div>
        </div>
      </el-col>
    </el-row>

    <div class="filter-bar">
      <el-form :inline="true" :model="filters" @submit.prevent>
        <el-form-item label="门店" v-if="!isPreparerRole">
          <el-select v-model="filters.store_id" placeholder="请选择门店" clearable style="width: 150px;">
            <el-option v-for="store in stores" :key="store.id" :label="store.name" :value="store.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="当前门店" v-if="isPreparerRole && authStore.storeName">
          <el-tag type="primary" effect="light">{{ authStore.storeName }}</el-tag>
        </el-form-item>
        <el-form-item label="时段">
          <el-select v-model="filters.time_slot_id" placeholder="请选择时段" clearable style="width: 150px;">
            <el-option v-for="slot in timeSlots" :key="slot.id" :label="slot.name" :value="slot.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态" v-if="isPreparerRole">
          <el-select v-model="statusFilter" placeholder="全部任务" clearable style="width: 150px;" @change="handleStatusFilterChange">
            <el-option label="待备料" value="pending" />
            <el-option label="备料中" value="preparing" />
            <el-option label="需补配" value="replenishment" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态" v-else>
          <el-select v-model="filters.status" placeholder="请选择状态" clearable style="width: 150px;">
            <el-option label="待备料" value="pending" />
            <el-option label="备料中" value="preparing" />
            <el-option label="需补配" value="replenishment" />
            <el-option label="待复核" value="reviewing" />
            <el-option label="可出品" value="ready" />
            <el-option label="已结束" value="completed" />
          </el-select>
        </el-form-item>
        <el-form-item label="我的任务" v-if="isPreparerRole">
          <el-switch v-model="onlyMine" @change="loadData" active-text="只看我负责" />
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
        <el-table-column label="门店" width="140" v-if="!isPreparerRole">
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
        <el-table-column label="操作" width="350" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.anomaly_status && row.anomaly_status !== 'none'"
              type="info"
              size="small"
              @click="handleViewAnomalies(row)"
            >
              <el-icon><Warning /></el-icon>
              查看异常
            </el-button>
            <el-button 
              v-if="row.status === 'pending' || row.status === 'replenishment'"
              type="primary" 
              size="small" 
              @click="handleStart(row)"
            >
              <el-icon><VideoPlay /></el-icon>
              开始备料
            </el-button>
            <el-button 
              v-if="row.status === 'preparing'"
              type="success" 
              size="small" 
              @click="handleFinish(row)"
            >
              <el-icon><CircleCheck /></el-icon>
              完成备料
            </el-button>
            <el-button 
              v-if="row.status === 'replenishment'"
              type="warning" 
              size="small" 
              @click="handleConfirmReplacement(row)"
            >
              <el-icon><Warning /></el-icon>
              确认替代
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="finishDialogVisible" title="完成备料" width="500px">
      <el-form :model="prepForm" label-width="100px">
        <el-form-item label="实际数量">
          <el-input-number v-model="prepForm.actual_quantity" :min="0" :max="1000" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="缺料配料">
          <el-input 
            v-model="prepForm.missing_ingredients" 
            type="textarea" 
            :rows="2" 
            placeholder="多个配料用逗号分隔"
          />
        </el-form-item>
        <el-form-item label="替代处理说明">
          <el-input 
            v-model="prepForm.replacement_notes" 
            type="textarea" 
            :rows="2" 
            placeholder="请说明替代方案"
          />
        </el-form-item>
        <el-form-item v-if="prepForm.missing_ingredients">
          <el-checkbox v-model="prepForm.replacement_confirmed">
            替代处理已确认
          </el-checkbox>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="finishDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitFinish">确定</el-button>
      </template>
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
const isPreparerRole = computed(() => authStore.role === 'preparer')

const loading = ref(false)
const tableData = ref([])
const stores = ref([])
const timeSlots = ref([])
const finishDialogVisible = ref(false)
const anomalyDialogVisible = ref(false)
const planAnomalies = ref([])
const planAnomaliesLoading = ref(false)
const currentPlanId = ref(null)
const statusFilter = ref('')
const onlyMine = ref(false)

const filters = reactive({
  store_id: null,
  time_slot_id: null,
  status: null
})

const prepForm = reactive({
  meal_plan_id: null,
  actual_quantity: 0,
  missing_ingredients: '',
  replacement_notes: '',
  replacement_confirmed: false
})

const stats = computed(() => {
  const data = tableData.value
  return {
    pending: data.filter(d => d.status === 'pending').length,
    preparing: data.filter(d => d.status === 'preparing').length,
    replenishment: data.filter(d => d.status === 'replenishment').length,
    done: data.filter(d => ['reviewing', 'ready', 'completed'].includes(d.status)).length
  }
})

const handleStatusFilterChange = (val) => {
  filters.status = val || null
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
    if (isPreparerRole.value) {
      if (authStore.storeId) {
        params.store_id = authStore.storeId
      }
      if (!filters.status) {
        params.statuses = ['pending', 'preparing', 'replenishment'].join(',')
      }
    }
    if (onlyMine.value) {
      params.my_preparation = true
    }
    const res = await api.getMealPlans(params)
    tableData.value = res
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '加载数据失败')
  } finally {
    loading.value = false
  }
}

const handleStart = async (row) => {
  try {
    await api.startPrepare(row.id)
    ElMessage.success('已开始备料')
    loadData()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '操作失败')
  }
}

const handleFinish = (row) => {
  currentPlanId.value = row.id
  Object.assign(prepForm, {
    meal_plan_id: row.id,
    actual_quantity: row.quantity,
    missing_ingredients: '',
    replacement_notes: '',
    replacement_confirmed: false
  })
  finishDialogVisible.value = true
}

const submitFinish = async () => {
  try {
    const result = await api.finishPrepare(currentPlanId.value, prepForm)
    if (result.anomaly_count && result.anomaly_count > 0) {
      ElMessage.warning(`备料完成，同时自动创建了 ${result.anomaly_count} 条异常记录，请及时处理`)
    } else {
      ElMessage.success('备料完成')
    }
    finishDialogVisible.value = false
    loadData()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '操作失败')
  }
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

const handleConfirmReplacement = async (row) => {
  ElMessageBox.confirm('确定要确认替代处理吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    await api.confirmReplacement(row.id)
    ElMessage.success('替代处理已确认')
    loadData()
  }).catch(() => {})
}

onMounted(() => {
  loadOptions()
  if (isPreparerRole.value && authStore.storeId) {
    filters.store_id = authStore.storeId
  }
  loadData()
})
</script>
