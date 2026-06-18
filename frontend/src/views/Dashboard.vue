<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">首页看板</h2>
      <el-button type="primary" @click="refreshData">
        <el-icon><Refresh /></el-icon>
        刷新数据
      </el-button>
    </div>

    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">今日待备料</span>
            <div class="card-icon" style="background: #ecf5ff; color: #409eff;">
              <el-icon><Clock /></el-icon>
            </div>
          </div>
          <div class="card-value">{{ stats.today_pending }}</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">今日备料中</span>
            <div class="card-icon" style="background: #fdf6ec; color: #e6a23c;">
              <el-icon><Loading /></el-icon>
            </div>
          </div>
          <div class="card-value">{{ stats.today_preparing }}</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">今日待复核</span>
            <div class="card-icon" style="background: #fef0f0; color: #f56c6c;">
              <el-icon><Warning /></el-icon>
            </div>
          </div>
          <div class="card-value">{{ stats.today_reviewing }}</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">今日已完成</span>
            <div class="card-icon" style="background: #f0f9eb; color: #67c23a;">
              <el-icon><CircleCheck /></el-icon>
            </div>
          </div>
          <div class="card-value">{{ stats.today_completed }}</div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="20" class="stats-row" style="margin-top: 20px;">
      <el-col :span="8">
        <div class="dashboard-card clickable-stat-card" @click="goToAnomalyList()">
          <div class="card-header">
            <span class="card-title">异常总数（近30天）</span>
            <div class="card-icon" style="background: #fef0f0; color: #f56c6c;">
              <el-icon><Warning /></el-icon>
            </div>
          </div>
          <div class="card-value" style="color: #f56c6c;">{{ stats.anomaly_count || 0 }}</div>
          <div class="card-subtitle">点击查看异常记录列表</div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="dashboard-card clickable-stat-card" @click="goToAnomalyList('pending')">
          <div class="card-header">
            <span class="card-title">待处理异常</span>
            <div class="card-icon" style="background: #fdf6ec; color: #e6a23c;">
              <el-icon><Timer /></el-icon>
            </div>
          </div>
          <div class="card-value" style="color: #e6a23c;">{{ stats.pending_anomaly_count || 0 }}</div>
          <div class="card-subtitle">点击查看待处理异常</div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="dashboard-card clickable-stat-card" @click="goToAnomalyList('closed')">
          <div class="card-header">
            <span class="card-title">已关闭异常</span>
            <div class="card-icon" style="background: #f0f9eb; color: #67c23a;">
              <el-icon><CircleCheck /></el-icon>
            </div>
          </div>
          <div class="card-value" style="color: #67c23a;">{{ stats.closed_anomaly_count || 0 }}</div>
          <div class="card-subtitle">点击查看已归档异常</div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">餐品缺料分布（近7天）</span>
          </div>
          <div ref="missingChart" class="chart-container"></div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">时段压力分布（今日）</span>
          </div>
          <div ref="pressureChart" class="chart-container"></div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">复核完成率</span>
          </div>
          <div style="display: flex; align-items: center; justify-content: space-around; padding: 20px;">
            <div style="text-align: center;">
              <el-progress 
                type="dashboard" 
                :percentage="reviewRate.review_rate" 
                :color="reviewRate.review_rate >= 80 ? '#67c23a' : '#e6a23c'"
                :width="150"
              />
              <div style="margin-top: 10px; font-size: 14px; color: #909399;">
                已复核 {{ reviewRate.reviewed }} / 总计 {{ reviewRate.total }}
              </div>
            </div>
            <div>
              <div style="margin-bottom: 15px;">
                <span style="color: #909399;">待复核：</span>
                <span style="font-size: 24px; font-weight: 600; color: #f56c6c;">{{ reviewRate.pending_review }}</span>
              </div>
              <div>
                <span style="color: #909399;">累计缺料：</span>
                <span style="font-size: 24px; font-weight: 600; color: #e6a23c;">{{ stats.missing_ingredient_count }}</span>
                <span style="color: #909399;"> 次</span>
              </div>
            </div>
          </div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">异常预警</span>
            <el-tag v-if="anomalies.length > 0" type="danger">
              {{ anomalies.length }} 项异常
            </el-tag>
          </div>
          <div style="max-height: 300px; overflow-y: auto;">
            <div 
              v-for="(item, index) in anomalies" 
              :key="index" 
              :class="['anomaly-card', `anomaly-${item.level}`]"
            >
              <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                <span style="font-weight: 600;">{{ item.type }}</span>
                <el-tag :type="item.level === 'high' ? 'danger' : item.level === 'medium' ? 'warning' : 'info'" size="small">
                  {{ item.level === 'high' ? '高' : item.level === 'medium' ? '中' : '低' }}
                </el-tag>
              </div>
              <div style="color: #606266; font-size: 13px;">{{ item.description }}</div>
            </div>
            <el-empty v-if="anomalies.length === 0" description="暂无异常" />
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">异常餐品分布（近7天）</span>
          </div>
          <div ref="anomalyMealChart" class="chart-container"></div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="dashboard-card">
          <div class="card-header">
            <span class="card-title">异常类型分布（近7天）</span>
          </div>
          <div ref="anomalyTypeChart" class="chart-container"></div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { api } from '@/api'

const router = useRouter()

const stats = ref({
  today_pending: 0,
  today_preparing: 0,
  today_reviewing: 0,
  today_completed: 0,
  total_plans: 0,
  completion_rate: 0,
  missing_ingredient_count: 0,
  anomaly_count: 0,
  pending_anomaly_count: 0,
  closed_anomaly_count: 0
})

const reviewRate = ref({
  total: 0,
  reviewed: 0,
  pending_review: 0,
  review_rate: 0
})

const missingDistribution = ref([])
const timeslotPressure = ref([])
const anomalies = ref([])
const anomalyMealDistribution = ref([])
const anomalyTypeDistribution = ref([])

const missingChart = ref(null)
const pressureChart = ref(null)
const anomalyMealChart = ref(null)
const anomalyTypeChart = ref(null)
let missingChartInstance = null
let pressureChartInstance = null
let anomalyMealChartInstance = null
let anomalyTypeChartInstance = null

const loadData = async () => {
  try {
    const [statsRes, reviewRes, missingRes, pressureRes, anomaliesRes, anomalyMealRes, anomalyTypeRes] = await Promise.all([
      api.getDashboardStats(),
      api.getReviewRate(),
      api.getMissingDistribution(),
      api.getTimeslotPressure(),
      api.getAnomalies(),
      api.getAnomalyMealDistribution(),
      api.getAnomalyTypeDistribution()
    ])
    stats.value = statsRes
    reviewRate.value = reviewRes
    missingDistribution.value = missingRes
    timeslotPressure.value = pressureRes
    anomalies.value = anomaliesRes
    anomalyMealDistribution.value = anomalyMealRes
    anomalyTypeDistribution.value = anomalyTypeRes

    await nextTick()
    renderMissingChart()
    renderPressureChart()
    renderAnomalyMealChart()
    renderAnomalyTypeChart()
  } catch (error) {
    console.error('加载数据失败:', error)
  }
}

const goToAnomalyList = (handling_status) => {
  const query = { has_anomaly: 'true' }
  if (handling_status) {
    query.anomaly_handling_status = handling_status
  }
  router.push({
    path: '/meal-plans',
    query
  })
}

const renderMissingChart = () => {
  if (!missingChart.value) return
  
  if (!missingChartInstance) {
    missingChartInstance = echarts.init(missingChart.value)
  }

  const data = missingDistribution.value.map(item => ({
    name: item.ingredient,
    value: item.count
  }))

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'value'
    },
    yAxis: {
      type: 'category',
      data: data.map(d => d.name)
    },
    series: [{
      type: 'bar',
      data: data.map(d => d.value),
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: '#f56c6c' },
          { offset: 1, color: '#e6a23c' }
        ])
      },
      label: {
        show: true,
        position: 'right'
      }
    }]
  }

  missingChartInstance.setOption(option)
}

const renderPressureChart = () => {
  if (!pressureChart.value) return
  
  if (!pressureChartInstance) {
    pressureChartInstance = echarts.init(pressureChart.value)
  }

  const data = timeslotPressure.value
  const option = {
    tooltip: {
      trigger: 'item'
    },
    legend: {
      bottom: '0',
      left: 'center'
    },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 10,
        borderColor: '#fff',
        borderWidth: 2
      },
      label: {
        show: true,
        formatter: '{b}: {c}'
      },
      data: data.map(d => ({
        name: d.time_slot_name,
        value: d.count
      }))
    }]
  }

  pressureChartInstance.setOption(option)
}

const renderAnomalyMealChart = () => {
  if (!anomalyMealChart.value) return
  
  if (!anomalyMealChartInstance) {
    anomalyMealChartInstance = echarts.init(anomalyMealChart.value)
  }

  const data = anomalyMealDistribution.value.map(item => ({
    name: item.meal_name,
    value: item.count
  }))

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'value'
    },
    yAxis: {
      type: 'category',
      data: data.map(d => d.name)
    },
    series: [{
      type: 'bar',
      data: data.map(d => d.value),
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: '#e6a23c' },
          { offset: 1, color: '#f56c6c' }
        ])
      },
      label: {
        show: true,
        position: 'right'
      }
    }]
  }

  anomalyMealChartInstance.setOption(option)
}

const renderAnomalyTypeChart = () => {
  if (!anomalyTypeChart.value) return
  
  if (!anomalyTypeChartInstance) {
    anomalyTypeChartInstance = echarts.init(anomalyTypeChart.value)
  }

  const data = anomalyTypeDistribution.value
  const colors = ['#f56c6c', '#e6a23c', '#409eff', '#909399']

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      bottom: '0',
      left: 'center'
    },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 10,
        borderColor: '#fff',
        borderWidth: 2
      },
      label: {
        show: true,
        formatter: '{b}: {c}'
      },
      data: data.map((d, idx) => ({
        name: d.anomaly_type,
        value: d.count,
        itemStyle: { color: colors[idx % colors.length] }
      }))
    }]
  }

  anomalyTypeChartInstance.setOption(option)
}

const refreshData = () => {
  loadData()
}

onMounted(() => {
  loadData()
  window.addEventListener('resize', () => {
    missingChartInstance?.resize()
    pressureChartInstance?.resize()
    anomalyMealChartInstance?.resize()
    anomalyTypeChartInstance?.resize()
  })
})
</script>
