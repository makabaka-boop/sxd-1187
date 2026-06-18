<template>
  <el-container class="layout-container">
    <el-aside :width="sidebarCollapsed ? '0px' : '220px'" class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="logo" @click="sidebarCollapsed = !sidebarCollapsed" style="cursor: pointer;">
        <el-icon size="32" color="#409EFF"><Food /></el-icon>
        <span class="logo-text" v-if="!sidebarCollapsed">轻食备餐系统</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        background-color="#001529"
        text-color="#fff"
        active-text-color="#409EFF"
        :collapse="sidebarCollapsed"
        :collapse-transition="false"
      >
        <el-menu-item index="/dashboard" v-if="authStore.visibleMenus.includes('dashboard')">
          <el-icon><Odometer /></el-icon>
          <span>首页看板</span>
        </el-menu-item>
        <el-menu-item index="/meal-plans" v-if="authStore.visibleMenus.includes('meal-plans')">
          <el-icon><List /></el-icon>
          <span>备餐计划</span>
        </el-menu-item>
        <el-menu-item index="/preparation" v-if="authStore.visibleMenus.includes('preparation')">
          <el-icon><Food /></el-icon>
          <span>备餐操作</span>
        </el-menu-item>
        <el-menu-item index="/review" v-if="authStore.visibleMenus.includes('review')">
          <el-icon><Check /></el-icon>
          <span>复核管理</span>
        </el-menu-item>
        <el-sub-menu index="/admin" v-if="authStore.visibleMenus.includes('admin')">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统管理</span>
          </template>
          <el-menu-item index="/admin/stores">
            <el-icon><Shop /></el-icon>
            <span>门店管理</span>
          </el-menu-item>
          <el-menu-item index="/admin/meals">
            <el-icon><Dish /></el-icon>
            <span>餐品管理</span>
          </el-menu-item>
          <el-menu-item index="/admin/ingredients">
            <el-icon><Box /></el-icon>
            <span>配料包管理</span>
          </el-menu-item>
          <el-menu-item index="/admin/time-slots">
            <el-icon><Clock /></el-icon>
            <span>时段管理</span>
          </el-menu-item>
          <el-menu-item index="/admin/staff">
            <el-icon><User /></el-icon>
            <span>人员管理</span>
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-button text @click="sidebarCollapsed = !sidebarCollapsed" class="toggle-btn">
            <el-icon size="20"><Fold v-if="!sidebarCollapsed" /><Expand v-else /></el-icon>
          </el-button>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item v-for="item in breadcrumbs" :key="item.path">
              {{ item.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <div class="current-store" v-if="authStore.storeName">
            <el-icon color="#409EFF"><Shop /></el-icon>
            <span>{{ authStore.storeName }}</span>
          </div>
          <el-dropdown trigger="click" @command="handleUserCommand">
            <span class="user-info">
              <el-avatar :size="34" :style="{ backgroundColor: roleAvatarBgColor }">
                {{ authStore.userName ? authStore.userName.charAt(0) : 'U' }}
              </el-avatar>
              <div class="user-detail">
                <div class="username">{{ authStore.userName || '未登录' }}</div>
                <div class="user-role">
                  <el-tag size="small" :type="roleTagType" effect="light">
                    {{ authStore.roleName || '未知角色' }}
                  </el-tag>
                </div>
              </div>
              <el-icon class="caret-icon"><CaretBottom /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <el-icon><UserFilled /></el-icon>
                  当前身份：{{ authStore.roleName }}
                </el-dropdown-item>
                <el-dropdown-item disabled v-if="authStore.storeName">
                  <el-icon><Shop /></el-icon>
                  所属门店：{{ authStore.storeName }}
                </el-dropdown-item>
                <el-dropdown-item divided command="switch">
                  <el-icon><Switch /></el-icon>
                  切换身份
                </el-dropdown-item>
                <el-dropdown-item command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const sidebarCollapsed = ref(false)

const activeMenu = computed(() => route.path)

const breadcrumbs = computed(() => {
  const matched = route.matched.filter(item => item.meta && item.meta.title)
  return matched.map(item => ({
    path: item.path,
    title: item.meta.title
  }))
})

const roleAvatarBgColor = computed(() => {
  const colors = { admin: '#409EFF', preparer: '#67c23a', reviewer: '#e6a23c' }
  return colors[authStore.role] || '#909399'
})

const roleTagType = computed(() => {
  const types = { admin: 'primary', preparer: 'success', reviewer: 'warning' }
  return types[authStore.role] || 'info'
})

const handleUserCommand = async (command) => {
  if (command === 'logout') {
    ElMessageBox.confirm('确定要退出当前登录吗？', '提示', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(async () => {
      await authStore.logout()
      ElMessage.success('已退出登录')
      router.push('/login')
    }).catch(() => {})
  } else if (command === 'switch') {
    ElMessageBox.confirm('切换身份将退出当前登录，确定继续吗？', '切换身份', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    }).then(async () => {
      await authStore.logout()
      router.push('/login')
    }).catch(() => {})
  }
}

onMounted(() => {
  if (authStore.isLoggedIn) {
    authStore.fetchMe().catch(() => {
      router.push('/login')
    })
  }
})
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

.sidebar {
  background: #001529;
  overflow-x: hidden;
  transition: width 0.3s;
  flex-shrink: 0;
}

.sidebar.collapsed {
  width: 0 !important;
  overflow: hidden;
}

.logo {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  height: 60px;
  padding: 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.logo-text {
  color: #fff;
  font-size: 18px;
  font-weight: 600;
}

.sidebar :deep(.el-menu) {
  border-right: none;
}

.sidebar :deep(.el-menu--collapse) {
  width: 64px;
}

.header {
  background: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toggle-btn {
  padding: 8px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.current-store {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  background: #ecf5ff;
  border-radius: 20px;
  font-size: 13px;
  color: #409EFF;
  font-weight: 500;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 8px;
  transition: background 0.2s;
}

.user-info:hover {
  background: #f5f7fa;
}

.user-detail {
  text-align: right;
  line-height: 1.3;
}

.username {
  color: #303133;
  font-size: 14px;
  font-weight: 600;
}

.user-role {
  margin-top: 2px;
}

.caret-icon {
  color: #909399;
}

.main-content {
  background: #f0f2f5;
  overflow-y: auto;
  padding: 0;
}

@media (max-width: 768px) {
  .logo-text {
    display: none;
  }

  .current-store span {
    display: none;
  }

  .user-detail {
    display: none;
  }

  .header-right {
    gap: 10px;
  }
}
</style>
