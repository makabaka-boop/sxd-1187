<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <el-icon :size="48" color="#409EFF"><Food /></el-icon>
        <h1 class="title">轻食备餐系统</h1>
        <p class="subtitle">请选择身份进入系统</p>
      </div>

      <div class="login-body">
        <el-tabs v-model="activeTab" class="login-tabs">
          <el-tab-pane label="选择人员" name="select">
            <el-form label-position="top">
              <el-form-item label="选择角色" v-if="!selectedRole">
                <div class="role-cards">
                  <div
                    v-for="role in roleOptions"
                    :key="role.value"
                    class="role-card"
                    :class="{ active: hoveredRole === role.value }"
                    @click="selectRole(role.value)"
                    @mouseenter="hoveredRole = role.value"
                    @mouseleave="hoveredRole = ''"
                  >
                    <el-icon :size="36" :color="role.color">
                      <component :is="role.icon" />
                    </el-icon>
                    <div class="role-info">
                      <div class="role-name">{{ role.label }}</div>
                      <div class="role-desc">{{ role.desc }}</div>
                    </div>
                  </div>
                </div>
              </el-form-item>

              <template v-if="selectedRole">
                <el-form-item>
                  <el-button text @click="selectedRole = ''; selectedStaffId = null;">
                    <el-icon><ArrowLeft /></el-icon>
                    返回重新选择角色
                  </el-button>
                </el-form-item>
                <el-form-item label="所属门店">
                  <el-select
                    v-model="filterStoreId"
                    placeholder="全部门店"
                    clearable
                    style="width: 100%;"
                  >
                    <el-option
                      v-for="store in storeList"
                      :key="store.id"
                      :label="store.name"
                      :value="store.id"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item label="选择人员">
                  <el-card
                    v-for="staff in filteredStaff"
                    :key="staff.id"
                    class="staff-card"
                    :class="{ selected: selectedStaffId === staff.id }"
                    shadow="hover"
                    @click="selectStaff(staff.id)"
                  >
                    <div class="staff-item">
                      <el-avatar :size="42" :style="{ backgroundColor: getRoleColor(staff.role) }">
                        {{ staff.name.charAt(0) }}
                      </el-avatar>
                      <div class="staff-detail">
                        <div class="staff-name">{{ staff.name }}</div>
                        <div class="staff-meta">
                          <el-tag size="small" :type="getRoleTagType(staff.role)">
                            {{ staff.role_name }}
                          </el-tag>
                          <span class="store-tag" v-if="staff.store_name">
                            <el-icon><Shop /></el-icon>
                            {{ staff.store_name }}
                          </span>
                        </div>
                      </div>
                      <el-icon class="check-icon" v-if="selectedStaffId === staff.id" color="#67c23a">
                        <CircleCheckFilled />
                      </el-icon>
                    </div>
                  </el-card>
                  <el-empty v-if="filteredStaff.length === 0" description="该角色暂无人员" />
                </el-form-item>
              </template>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="搜索姓名" name="search">
            <el-form label-position="top">
              <el-form-item label="输入姓名">
                <el-input
                  v-model="searchKeyword"
                  placeholder="请输入人员姓名搜索"
                  clearable
                  @input="handleSearch"
                >
                  <template #prefix>
                    <el-icon><Search /></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <el-form-item label="搜索结果">
                <el-card
                  v-for="staff in searchedStaff"
                  :key="staff.id"
                  class="staff-card"
                  :class="{ selected: selectedStaffId === staff.id }"
                  shadow="hover"
                  @click="selectStaff(staff.id)"
                >
                  <div class="staff-item">
                    <el-avatar :size="42" :style="{ backgroundColor: getRoleColor(staff.role) }">
                      {{ staff.name.charAt(0) }}
                    </el-avatar>
                    <div class="staff-detail">
                      <div class="staff-name">{{ staff.name }}</div>
                      <div class="staff-meta">
                        <el-tag size="small" :type="getRoleTagType(staff.role)">
                          {{ staff.role_name }}
                        </el-tag>
                        <span class="store-tag" v-if="staff.store_name">
                          <el-icon><Shop /></el-icon>
                          {{ staff.store_name }}
                        </span>
                      </div>
                    </div>
                    <el-icon class="check-icon" v-if="selectedStaffId === staff.id" color="#67c23a">
                      <CircleCheckFilled />
                    </el-icon>
                  </div>
                </el-card>
                <el-empty v-if="searchedStaff.length === 0 && searchKeyword" description="未找到匹配人员" />
              </el-form-item>
            </el-form>
          </el-tab-pane>
        </el-tabs>
      </div>

      <div class="login-footer">
        <el-button
          type="primary"
          size="large"
          style="width: 100%;"
          :disabled="!selectedStaffId || loggingIn"
          @click="handleLogin"
        >
          <el-icon v-if="loggingIn"><Loading /></el-icon>
          <span v-else><User /></span>
          {{ loggingIn ? '进入中...' : (selectedStaffId ? '以该身份进入系统' : '请先选择人员') }}
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { ROLE_MAP } from '@/utils/constants'

const router = useRouter()
const authStore = useAuthStore()

const activeTab = ref('select')
const hoveredRole = ref('')
const selectedRole = ref('')
const filterStoreId = ref(null)
const searchKeyword = ref('')
const selectedStaffId = ref(null)
const loggingIn = ref(false)
const staffList = ref([])
const storeList = ref([])

const roleOptions = [
  { value: 'admin', label: '管理员', desc: '管理系统全部功能', icon: 'Setting', color: '#409EFF' },
  { value: 'preparer', label: '备餐人员', desc: '处理备餐相关任务', icon: 'Food', color: '#67c23a' },
  { value: 'reviewer', label: '复核人员', desc: '负责复核出品', icon: 'Check', color: '#e6a23c' }
]

const filteredStaff = computed(() => {
  let list = staffList.value
  if (selectedRole.value) {
    list = list.filter(s => s.role === selectedRole.value)
  }
  if (filterStoreId.value) {
    list = list.filter(s => s.store_id === filterStoreId.value)
  }
  return list
})

const searchedStaff = computed(() => {
  if (!searchKeyword.value) return []
  const kw = searchKeyword.value.toLowerCase()
  return staffList.value.filter(s =>
    s.name.toLowerCase().includes(kw) ||
    (s.phone && s.phone.includes(kw))
  )
})

const getRoleColor = (role) => {
  const colors = { admin: '#409EFF', preparer: '#67c23a', reviewer: '#e6a23c' }
  return colors[role] || '#909399'
}

const getRoleTagType = (role) => {
  const types = { admin: 'primary', preparer: 'success', reviewer: 'warning' }
  return types[role] || 'info'
}

const selectRole = (role) => {
  selectedRole.value = role
  selectedStaffId.value = null
}

const selectStaff = (id) => {
  selectedStaffId.value = id
}

const handleSearch = () => {
  selectedStaffId.value = null
}

const loadData = async () => {
  try {
    staffList.value = await api.getStaffList()
    const storeMap = new Map()
    staffList.value.forEach(s => {
      if (s.store_id && s.store_name && !storeMap.has(s.store_id)) {
        storeMap.set(s.store_id, { id: s.store_id, name: s.store_name })
      }
    })
    storeList.value = Array.from(storeMap.values())
  } catch (e) {
    ElMessage.error('加载人员列表失败')
  }
}

const handleLogin = async () => {
  if (!selectedStaffId.value) return
  loggingIn.value = true
  try {
    await authStore.login(selectedStaffId.value)
    const staff = staffList.value.find(s => s.id === selectedStaffId.value)
    ElMessage.success(`欢迎，${staff?.name || ''}（${ROLE_MAP[staff?.role] || ''}）`)
    router.push(authStore.defaultRoute)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '进入系统失败')
  } finally {
    loggingIn.value = false
  }
}

onMounted(() => {
  loadData()
  if (authStore.isLoggedIn) {
    router.push(authStore.defaultRoute)
  }
})
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.login-card {
  width: 100%;
  max-width: 520px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  overflow: hidden;
}

.login-header {
  padding: 40px 32px 20px;
  text-align: center;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8f0 100%);
}

.title {
  margin: 12px 0 4px;
  font-size: 24px;
  color: #303133;
  font-weight: 600;
}

.subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.login-body {
  padding: 24px 32px 8px;
  max-height: 480px;
  overflow-y: auto;
}

.login-tabs :deep(.el-tabs__header) {
  margin-bottom: 16px;
}

.role-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.role-card {
  border: 2px solid #ebeef5;
  border-radius: 12px;
  padding: 16px 12px;
  text-align: center;
  cursor: pointer;
  transition: all 0.25s;
  background: #fff;
}

.role-card:hover,
.role-card.active {
  border-color: #409EFF;
  background: #ecf5ff;
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(64, 158, 255, 0.2);
}

.role-card :deep(.el-icon) {
  margin-bottom: 8px;
}

.role-name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 2px;
}

.role-desc {
  font-size: 11px;
  color: #909399;
}

.staff-card {
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.2s;
  border: 2px solid transparent;
}

.staff-card.selected {
  border-color: #67c23a;
  background: #f0f9eb;
}

.staff-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.staff-detail {
  flex: 1;
  min-width: 0;
}

.staff-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.staff-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 12px;
  color: #909399;
}

.store-tag {
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.check-icon {
  font-size: 24px;
}

.login-footer {
  padding: 16px 32px 32px;
  border-top: 1px solid #ebeef5;
}
</style>
