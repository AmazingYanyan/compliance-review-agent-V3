import { LICENSE_STATUS_TEXT, listLicenses, type LicenseStatus } from '@/api/license-tasks'
import { type TaskStatus } from '@/mock/tasks'
import { useUserStore } from '@/store/modules/user'

const overviewStatus: Record<LicenseStatus, TaskStatus> = {
  queued: 'pending',
  processing: 'pending',
  ready: 'in_review',
  failed: 'pending',
  completed: 'completed'
}

export interface TaskDirectoryItem {
  id: string
  companyName: string
  typeLabel: string
  createdAt: string
  materialCount: number
  status: TaskStatus
  statusLabel: string
}

export function useTaskDirectory() {
  const userStore = useUserStore()
  const tasks = shallowRef<TaskDirectoryItem[]>([])
  const loading = ref(false)
  const loadFailed = ref(false)
  let pending: AbortController | undefined

  async function refresh() {
    pending?.abort()
    const controller = new AbortController()
    pending = controller
    loading.value = true
    loadFailed.value = false
    try {
      const results = await listLicenses(controller.signal)
      if (controller.signal.aborted) return
      tasks.value = results.map((task) => ({
        id: task.id,
        companyName: task.companyName,
        typeLabel: task.subject,
        createdAt: task.createdAt,
        materialCount: 1,
        status: overviewStatus[task.status],
        statusLabel: LICENSE_STATUS_TEXT[task.status]
      }))
    } catch {
      if (!controller.signal.aborted) {
        tasks.value = []
        loadFailed.value = true
      }
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  }

  watch(
    () => userStore.getUserInfo.id,
    (id) => {
      pending?.abort()
      tasks.value = []
      loading.value = false
      loadFailed.value = false
      if (id) void refresh()
    },
    { immediate: true }
  )
  onActivated(() => {
    if (userStore.getUserInfo.id && !loading.value) void refresh()
  })
  onUnmounted(() => pending?.abort())

  return { tasks, loading, loadFailed, refresh }
}
