export const STATUS_MAP = {
  pending: { label: '待备料', class: 'status-pending' },
  preparing: { label: '备料中', class: 'status-preparing' },
  reviewing: { label: '待复核', class: 'status-reviewing' },
  replenishment: { label: '需补配', class: 'status-replenishment' },
  ready: { label: '可出品', class: 'status-ready' },
  completed: { label: '已结束', class: 'status-completed' }
}

export const STATUS_OPTIONS = [
  { value: 'pending', label: '待备料' },
  { value: 'preparing', label: '备料中' },
  { value: 'reviewing', label: '待复核' },
  { value: 'replenishment', label: '需补配' },
  { value: 'ready', label: '可出品' },
  { value: 'completed', label: '已结束' }
]

export const ROLE_MAP = {
  admin: '管理员',
  preparer: '备餐人员',
  reviewer: '复核人员'
}

export const ROLE_OPTIONS = [
  { value: 'admin', label: '管理员' },
  { value: 'preparer', label: '备餐人员' },
  { value: 'reviewer', label: '复核人员' }
]

export const ANOMALY_TYPE_MAP = {
  missing_ingredient: { label: '缺料异常', class: 'anomaly-missing' },
  quantity_deviation: { label: '实做数量偏差', class: 'anomaly-quantity' },
  ingredient_replacement: { label: '替换食材', class: 'anomaly-replacement' },
  review_failed: { label: '复核不通过', class: 'anomaly-review' }
}

export const ANOMALY_TYPE_OPTIONS = [
  { value: 'missing_ingredient', label: '缺料异常' },
  { value: 'quantity_deviation', label: '实做数量偏差' },
  { value: 'ingredient_replacement', label: '替换食材' },
  { value: 'review_failed', label: '复核不通过' }
]

export const ANOMALY_STATUS_MAP = {
  none: { label: '无异常', class: 'anomaly-none', tagType: 'success' },
  has_pending: { label: '待处理异常', class: 'anomaly-has-pending', tagType: 'danger' },
  processing: { label: '处理中异常', class: 'anomaly-processing', tagType: 'warning' },
  all_closed: { label: '异常已关闭', class: 'anomaly-all-closed', tagType: 'info' }
}

export const ANOMALY_STATUS_OPTIONS = [
  { value: 'none', label: '无异常' },
  { value: 'has_pending', label: '待处理异常' },
  { value: 'processing', label: '处理中异常' },
  { value: 'all_closed', label: '异常已关闭' }
]

export const HANDLING_STATUS_MAP = {
  pending: { label: '待处理', class: 'handling-pending', tagType: 'danger' },
  processing: { label: '处理中', class: 'handling-processing', tagType: 'warning' },
  closed: { label: '已关闭', class: 'handling-closed', tagType: 'success' }
}

export const SEVERITY_MAP = {
  low: { label: '低', class: 'severity-low', tagType: 'info' },
  medium: { label: '中', class: 'severity-medium', tagType: 'warning' },
  high: { label: '高', class: 'severity-high', tagType: 'danger' }
}
