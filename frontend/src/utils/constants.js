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
