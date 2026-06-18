<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">人员管理</h2>
      <div>
        <el-select v-model="filterRole" placeholder="按角色筛选" clearable style="width: 150px; margin-right: 10px;">
          <el-option v-for="item in ROLE_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-button type="primary" @click="handleAdd">
          <el-icon><Plus /></el-icon>
          新增人员
        </el-button>
      </div>
    </div>

    <div class="table-container">
      <el-table :data="tableData" border stripe v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="姓名" width="120" />
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="getRoleTagType(row.role)">
              {{ ROLE_MAP[row.role] }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="所属门店" width="150">
          <template #default="{ row }">
            {{ stores.find(s => s.id === row.store_id)?.name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="联系电话" width="150" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '在职' : '离职' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="handleEdit(row)">编辑</el-button>
            <el-button v-if="row.is_active" type="danger" size="small" link @click="handleDelete(row)">停用</el-button>
            <el-tag v-else type="info" size="small">已停用</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑人员' : '新增人员'" width="500px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" placeholder="请输入姓名" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role" placeholder="请选择角色" style="width: 100%;">
            <el-option v-for="item in ROLE_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属门店" prop="store_id">
          <el-select v-model="form.store_id" placeholder="请选择门店" clearable style="width: 100%;">
            <el-option v-for="store in stores" :key="store.id" :label="store.name" :value="store.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="联系电话">
          <el-input v-model="form.phone" placeholder="请输入联系电话" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import { ROLE_MAP, ROLE_OPTIONS } from '@/utils/constants'

const loading = ref(false)
const tableData = ref([])
const stores = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)
const filterRole = ref(null)

const form = reactive({
  id: null,
  name: '',
  role: '',
  store_id: null,
  phone: ''
})

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

const getRoleTagType = (role) => {
  const types = {
    admin: 'danger',
    preparer: 'primary',
    reviewer: 'success'
  }
  return types[role] || 'info'
}

const loadStores = async () => {
  const res = await api.getStores()
  stores.value = res.filter(s => s.is_active)
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await api.getStaff(filterRole.value ? { role: filterRole.value } : {})
    tableData.value = res
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

watch(filterRole, () => {
  loadData()
})

const handleAdd = () => {
  isEdit.value = false
  Object.assign(form, { id: null, name: '', role: '', store_id: null, phone: '' })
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
          await api.updateStaff(form.id, form)
          ElMessage.success('更新成功')
        } else {
          await api.createStaff(form)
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
  ElMessageBox.confirm('确定要停用该人员吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    await api.deleteStaff(row.id)
    ElMessage.success('已停用')
    loadData()
  }).catch(() => {})
}

onMounted(() => {
  loadStores()
  loadData()
})
</script>
