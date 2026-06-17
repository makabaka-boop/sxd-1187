<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">配料包管理</h2>
      <div>
        <el-select v-model="filterMealId" placeholder="选择餐品筛选" clearable style="width: 200px; margin-right: 10px;">
          <el-option v-for="meal in meals" :key="meal.id" :label="meal.name" :value="meal.id" />
        </el-select>
        <el-button type="primary" @click="handleAdd">
          <el-icon><Plus /></el-icon>
          新增配料包
        </el-button>
      </div>
    </div>

    <div class="table-container">
      <el-table :data="tableData" border stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column label="所属餐品" width="150">
          <template #default="{ row }">
            {{ meals.find(m => m.id === row.meal_id)?.name }}
          </template>
        </el-table-column>
        <el-table-column prop="name" label="配料包名称" min-width="150" />
        <el-table-column prop="ingredients" label="配料清单" min-width="250" show-overflow-tooltip />
        <el-table-column label="规格" width="120">
          <template #default="{ row }">
            {{ row.quantity }}{{ row.unit }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button type="warning" size="small" link @click="handleViewAnomalies(row)">查看异常</el-button>
            <el-button type="primary" size="small" link @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" size="small" link @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑配料包' : '新增配料包'" width="500px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="所属餐品" prop="meal_id">
          <el-select v-model="form.meal_id" placeholder="请选择餐品" style="width: 100%;">
            <el-option v-for="meal in meals" :key="meal.id" :label="meal.name" :value="meal.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="配料包名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入配料包名称" />
        </el-form-item>
        <el-form-item label="配料清单">
          <el-input v-model="form.ingredients" type="textarea" :rows="2" placeholder="多个配料用逗号分隔" />
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number v-model="form.quantity" :min="0" :precision="2" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="单位">
          <el-select v-model="form.unit" placeholder="请选择单位" style="width: 100%;">
            <el-option label="g" value="g" />
            <el-option label="kg" value="kg" />
            <el-option label="ml" value="ml" />
            <el-option label="份" value="份" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="anomalyDialogVisible" title="关联异常记录" width="900px">
      <el-table :data="anomalyRecords" border stripe v-loading="anomalyLoading">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column label="计划日期" width="110">
          <template #default="{ row }">
            {{ row.meal_plan?.plan_date }}
          </template>
        </el-table-column>
        <el-table-column label="时段" width="80">
          <template #default="{ row }">
            {{ row.meal_plan?.time_slot?.name }}
          </template>
        </el-table-column>
        <el-table-column label="餐品" width="120">
          <template #default="{ row }">
            {{ row.meal_plan?.meal?.name }}
          </template>
        </el-table-column>
        <el-table-column label="门店" width="100">
          <template #default="{ row }">
            {{ row.meal_plan?.store?.name }}
          </template>
        </el-table-column>
        <el-table-column label="异常类型" width="110">
          <template #default="{ row }">
            <el-tag :type="ANOMALY_TYPE_MAP[row.anomaly_type]?.tagType || 'info'">
              {{ ANOMALY_TYPE_MAP[row.anomaly_type]?.label || row.anomaly_type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="严重度" width="80">
          <template #default="{ row }">
            <el-tag :type="SEVERITY_MAP[row.severity]?.tagType || 'warning'">
              {{ SEVERITY_MAP[row.severity]?.label || row.severity }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="处理状态" width="90">
          <template #default="{ row }">
            <el-tag :type="HANDLING_STATUS_MAP[row.handling_status]?.tagType || 'info'">
              {{ HANDLING_STATUS_MAP[row.handling_status]?.label || row.handling_status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="anomaly_reason" label="异常原因" min-width="140" show-overflow-tooltip />
        <el-table-column label="上报人" width="90">
          <template #default="{ row }">
            {{ row.reporter?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="150">
          <template #default="{ row }">
            {{ row.created_at }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="handleViewAnomalyDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="anomalyRecords.length === 0 && !anomalyLoading" description="暂无关联异常记录" />

      <el-dialog v-model="anomalyDetailVisible" title="异常详情" width="600px" append-to-body>
        <el-descriptions :column="2" border v-if="currentAnomaly">
          <el-descriptions-item label="异常ID">{{ currentAnomaly.id }}</el-descriptions-item>
          <el-descriptions-item label="异常类型">
            <el-tag :type="ANOMALY_TYPE_MAP[currentAnomaly.anomaly_type]?.tagType || 'info'">
              {{ ANOMALY_TYPE_MAP[currentAnomaly.anomaly_type]?.label }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="严重程度">
            <el-tag :type="SEVERITY_MAP[currentAnomaly.severity]?.tagType || 'warning'">
              {{ SEVERITY_MAP[currentAnomaly.severity]?.label }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="处理状态">
            <el-tag :type="HANDLING_STATUS_MAP[currentAnomaly.handling_status]?.tagType || 'info'">
              {{ HANDLING_STATUS_MAP[currentAnomaly.handling_status]?.label }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="计划数量">{{ currentAnomaly.plan_quantity || '-' }}</el-descriptions-item>
          <el-descriptions-item label="实际数量">{{ currentAnomaly.actual_quantity || '-' }}</el-descriptions-item>
          <el-descriptions-item label="最终数量">{{ currentAnomaly.final_quantity || '-' }}</el-descriptions-item>
          <el-descriptions-item label="是否关闭">{{ currentAnomaly.is_closed ? '是' : '否' }}</el-descriptions-item>
          <el-descriptions-item label="异常原因" :span="2">{{ currentAnomaly.anomaly_reason || '-' }}</el-descriptions-item>
          <el-descriptions-item label="处理说明" :span="2">{{ currentAnomaly.handling_notes || '-' }}</el-descriptions-item>
          <el-descriptions-item label="复核判定" :span="2">{{ currentAnomaly.review_verdict || '-' }}</el-descriptions-item>
          <el-descriptions-item label="缺料配料" :span="2">{{ currentAnomaly.missing_ingredients || '-' }}</el-descriptions-item>
          <el-descriptions-item label="上报人">{{ currentAnomaly.reporter?.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="处理人">{{ currentAnomaly.handler?.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="关闭人">{{ currentAnomaly.closer?.name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ currentAnomaly.created_at }}</el-descriptions-item>
          <el-descriptions-item label="关闭时间">{{ currentAnomaly.closed_at || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-dialog>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import { ANOMALY_TYPE_MAP, SEVERITY_MAP, HANDLING_STATUS_MAP } from '@/utils/constants'

const loading = ref(false)
const tableData = ref([])
const meals = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)
const filterMealId = ref(null)

const anomalyDialogVisible = ref(false)
const anomalyDetailVisible = ref(false)
const anomalyLoading = ref(false)
const anomalyRecords = ref([])
const currentAnomaly = ref(null)

const form = reactive({
  id: null,
  meal_id: null,
  name: '',
  ingredients: '',
  quantity: 0,
  unit: 'g'
})

const rules = {
  meal_id: [{ required: true, message: '请选择餐品', trigger: 'change' }],
  name: [{ required: true, message: '请输入配料包名称', trigger: 'blur' }]
}

const loadMeals = async () => {
  const res = await api.getMeals()
  meals.value = res.filter(m => m.is_active)
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await api.getIngredientPackages(filterMealId.value)
    tableData.value = res
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

watch(filterMealId, () => {
  loadData()
})

const handleAdd = () => {
  isEdit.value = false
  Object.assign(form, { id: null, meal_id: null, name: '', ingredients: '', quantity: 0, unit: 'g' })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  isEdit.value = true
  Object.assign(form, row)
  dialogVisible.value = true
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (valid) {
      try {
        if (isEdit.value) {
          await api.updateIngredientPackage(form.id, form)
          ElMessage.success('更新成功')
        } else {
          await api.createIngredientPackage(form)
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
  ElMessageBox.confirm('确定要删除该配料包吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    await api.deleteIngredientPackage(row.id)
    ElMessage.success('已删除')
    loadData()
  }).catch(() => {})
}

const handleViewAnomalies = async (row) => {
  anomalyDialogVisible.value = true
  anomalyLoading.value = true
  try {
    const res = await api.getAnomaliesByIngredientPackage(row.id)
    anomalyRecords.value = res
  } catch (error) {
    ElMessage.error('加载异常记录失败')
  } finally {
    anomalyLoading.value = false
  }
}

const handleViewAnomalyDetail = (row) => {
  currentAnomaly.value = row
  anomalyDetailVisible.value = true
}

onMounted(() => {
  loadMeals()
  loadData()
})
</script>
