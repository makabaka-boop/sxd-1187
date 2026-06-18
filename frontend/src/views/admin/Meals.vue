<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">餐品管理</h2>
      <el-button type="primary" @click="handleAdd">
        <el-icon><Plus /></el-icon>
        新增餐品
      </el-button>
    </div>

    <div class="table-container">
      <el-table :data="tableData" border stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="餐品名称" min-width="150" />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="price" label="价格" width="100">
          <template #default="{ row }">
            ¥{{ row.price?.toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button type="warning" size="small" link @click="handleViewAnomalies(row)">查看异常</el-button>
            <el-button type="primary" size="small" link @click="handleEdit(row)">编辑</el-button>
            <el-button v-if="row.is_active" type="danger" size="small" link @click="handleDelete(row)">停用</el-button>
            <el-tag v-else type="info" size="small">已停用</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑餐品' : '新增餐品'" width="500px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="餐品名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入餐品名称" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" placeholder="请选择分类" clearable style="width: 100%;">
            <el-option label="沙拉" value="沙拉" />
            <el-option label="主食" value="主食" />
            <el-option label="素食" value="素食" />
            <el-option label="轻食" value="轻食" />
          </el-select>
        </el-form-item>
        <el-form-item label="价格">
          <el-input-number v-model="form.price" :min="0" :precision="2" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="请输入描述" />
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
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import { ANOMALY_TYPE_MAP, SEVERITY_MAP, HANDLING_STATUS_MAP } from '@/utils/constants'

const loading = ref(false)
const tableData = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)

const anomalyDialogVisible = ref(false)
const anomalyDetailVisible = ref(false)
const anomalyLoading = ref(false)
const anomalyRecords = ref([])
const currentAnomaly = ref(null)
const currentMeal = ref(null)

const form = reactive({
  id: null,
  name: '',
  category: '',
  price: 0,
  description: ''
})

const rules = {
  name: [{ required: true, message: '请输入餐品名称', trigger: 'blur' }]
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await api.getMeals()
    tableData.value = res
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

const handleAdd = () => {
  isEdit.value = false
  Object.assign(form, { id: null, name: '', category: '', price: 0, description: '' })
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
          await api.updateMeal(form.id, form)
          ElMessage.success('更新成功')
        } else {
          await api.createMeal(form)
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
  ElMessageBox.confirm('确定要停用该餐品吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    await api.deleteMeal(row.id)
    ElMessage.success('已停用')
    loadData()
  }).catch(() => {})
}

const handleViewAnomalies = async (row) => {
  currentMeal.value = row
  anomalyDialogVisible.value = true
  anomalyLoading.value = true
  try {
    const res = await api.getAnomaliesByMeal(row.id)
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
  loadData()
})
</script>
