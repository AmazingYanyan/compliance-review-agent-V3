<!-- 我的任务列表 -->
<template>
  <div class="task-list-page">
    <header class="task-list-heading">
      <div>
        <h1>我的任务</h1>
        <p>查找审查任务、查看进度，或新建企业核对任务。</p>
      </div>
      <ElButton type="primary" :icon="Plus" class="task-list-create" @click="openCreateDialog">
        新建任务
      </ElButton>
    </header>

    <div class="task-list-filter" aria-label="任务筛选">
      <TaskSearch v-model="searchForm" @search="handleSearch" @reset="handleReset" />
    </div>

    <ElCard class="task-list-results" shadow="never">
      <ArtTableHeader v-model:columns="columnChecks" @refresh="refreshData">
        <template #left>
          <div class="task-list-results__title">
            <h2>任务列表</h2>
            <span class="task-list-count" role="status">{{ taskRows.length }} 项</span>
            <span class="review-data-label">模拟数据</span>
          </div>
        </template>
      </ArtTableHeader>

      <!-- 任务表格 -->
      <ArtTable v-if="taskRows.length" :data="taskRows" :columns="columns" row-key="id">
        <!-- 企业名称 -->
        <template #companyName="{ row }">
          <div class="task-company">
            <span class="task-company__icon"
              ><ElIcon aria-hidden="true"><OfficeBuilding /></ElIcon
            ></span>
            <div class="task-company__details">
              <RouterLink
                class="task-company__name"
                :to="{ name: 'TaskWorkbench', params: { taskId: row.id } }"
              >
                {{ row.companyName }}
              </RouterLink>
              <span class="task-company__id">{{ row.id }}</span>
              <div class="task-company__status">
                <span class="review-status" :data-status="row.status">{{
                  getStatusText(row)
                }}</span>
              </div>
            </div>
          </div>
        </template>

        <!-- 客户类型 -->
        <template #customerType="{ row }">
          {{ getCustomerTypeText(row) }}
        </template>

        <!-- 任务状态 -->
        <template #status="{ row }">
          <span class="review-status" :data-status="row.status">{{ getStatusText(row) }}</span>
        </template>

        <!-- 操作 -->
        <template #operation="{ row }">
          <ElButton type="primary" link class="task-row-action" @click="goWorkbench(row)" v-ripple>
            {{ getActionText(row) }}
            <ElIcon class="task-row-arrow" aria-hidden="true"><ArrowRight /></ElIcon>
          </ElButton>
        </template>
      </ArtTable>

      <!-- 空状态：暂无任务 / 筛选无结果 -->
      <div v-else class="task-empty">
        <ElEmpty :description="emptyDescription" :image-size="120">
          <ElButton v-if="hasFilter" type="primary" @click="handleReset">重置筛选</ElButton>
          <ElButton v-else type="primary" @click="openCreateDialog">新建任务</ElButton>
        </ElEmpty>
      </div>
    </ElCard>

    <!-- 新建任务 -->
    <TaskCreateDialog v-model:visible="dialogVisible" @submit="handleCreate" />
  </div>
</template>

<script setup lang="ts">
  import { ArrowRight, OfficeBuilding, Plus } from '@element-plus/icons-vue'
  import { useTableColumns } from '@/hooks/core/useTableColumns'
  import { useUserStore } from '@/store/modules/user'
  import {
    CUSTOMER_TYPE_TEXT,
    TASK_STATUS_TEXT,
    createTask,
    formatTaskTime,
    getListQuery,
    listTasks,
    matchTask,
    setListQuery,
    type CustomerType,
    type ReviewTask,
    type TaskListQuery,
    type TaskStatus
  } from '@/mock/tasks'
  import TaskSearch from './modules/task-search.vue'
  import TaskCreateDialog from './modules/task-create-dialog.vue'

  defineOptions({ name: 'TaskList' })

  /** 各状态在列表中的主操作 */
  const STATUS_ACTION_TEXT: Record<TaskStatus, string> = {
    pending: '开始',
    in_review: '继续核对',
    completed: '查看'
  }

  /** 客户类型文案（表格插槽的行数据为 any，统一在此收口类型） */
  const getCustomerTypeText = (row: ReviewTask) => CUSTOMER_TYPE_TEXT[row.customerType]

  /** 任务状态文案 */
  const getStatusText = (row: ReviewTask) => TASK_STATUS_TEXT[row.status]

  /** 列表主操作文案 */
  const getActionText = (row: ReviewTask) => STATUS_ACTION_TEXT[row.status]

  const router = useRouter()

  /** 搜索表单（企业名称 + 任务状态） */
  const searchForm = ref<TaskListQuery>({ companyName: '', status: 'all' })
  /** 新建任务弹窗可见性 */
  const dialogVisible = ref(false)

  /** 当前列表数据 */
  const taskRows = ref<ReviewTask[]>([])

  /** 是否存在筛选条件 */
  const hasFilter = computed(
    () => Boolean(searchForm.value.companyName.trim()) || searchForm.value.status !== 'all'
  )

  /** 空状态文案 */
  const emptyDescription = computed(() => (hasFilter.value ? '未找到符合条件的任务' : '暂无任务'))

  const { columns, columnChecks } = useTableColumns(() => [
    {
      prop: 'companyName',
      label: '企业名称',
      minWidth: 220,
      useSlot: true
    },
    {
      prop: 'customerType',
      label: '客户类型',
      width: 110,
      useSlot: true
    },
    {
      prop: 'status',
      label: '任务状态',
      width: 110,
      useSlot: true
    },
    {
      prop: 'createdAt',
      label: '创建时间',
      width: 170,
      formatter: (row: ReviewTask) => formatTaskTime(row.createdAt)
    },
    {
      prop: 'operation',
      label: '操作',
      width: 110,
      fixed: 'right',
      useSlot: true
    }
  ])

  /**
   * 刷新列表
   */
  const refreshData = () => {
    taskRows.value = listTasks(searchForm.value)
  }

  /**
   * 搜索
   */
  const handleSearch = (params: TaskListQuery) => {
    searchForm.value = { ...params }
    setListQuery(searchForm.value)
    refreshData()
  }

  /**
   * 重置筛选条件
   */
  const handleReset = () => {
    searchForm.value = { companyName: '', status: 'all' }
    setListQuery(searchForm.value)
    refreshData()
  }

  /**
   * 打开新建任务弹窗
   */
  const openCreateDialog = () => {
    dialogVisible.value = true
  }

  /**
   * 新建任务
   *
   * 新任务为「待核对」；若当前筛选条件会把它隐藏，则同时清除企业名称与状态筛选。
   */
  const handleCreate = (payload: { companyName: string; customerType: CustomerType }) => {
    const task = createTask(payload)
    ElMessage.success('任务创建成功')

    if (!matchTask(task, searchForm.value)) {
      searchForm.value = { companyName: '', status: 'all' }
      setListQuery(searchForm.value)
      ElMessage.info('已清除筛选条件，可直接查看新任务')
    }

    refreshData()
  }

  /**
   * 进入核对工作台
   */
  const goWorkbench = (row: ReviewTask) => {
    router.push({ name: 'TaskWorkbench', params: { taskId: row.id } })
  }

  const userStore = useUserStore()
  watch(
    () => userStore.getUserInfo.id,
    () => {
      // 恢复上次离开列表时的搜索与筛选条件
      searchForm.value = getListQuery()
      refreshData()
    },
    { immediate: true }
  )
</script>

<style lang="scss" scoped>
  .task-list-page {
    display: grid;
    gap: 18px;
    align-content: start;
    max-width: 1360px;
    padding: 14px 0 24px;
    margin-inline: auto;
    color: var(--review-ink);
  }

  .task-list-page.el-full-screen {
    max-width: none;
    padding: 18px;
    background: var(--review-canvas);
  }

  .task-list-heading {
    display: flex;
    gap: 16px;
    align-items: center;
    justify-content: space-between;

    h1 {
      font-size: clamp(23px, 3vw, 31px);
      font-weight: 700;
      line-height: 1.25;
    }

    p {
      margin-top: 7px;
      font-size: 13px;
      line-height: 1.65;
      color: var(--review-muted);
    }
  }

  .task-list-create {
    --el-button-bg-color: #0c6b60;
    --el-button-border-color: #0c6b60;
    --el-button-hover-bg-color: #115b54;
    --el-button-hover-border-color: #115b54;
    --el-button-active-bg-color: #09453f;
    --el-button-active-border-color: #09453f;

    min-height: 38px;
    font-weight: 600;
    border-radius: 8px;
  }

  .task-list-filter,
  .task-list-results {
    min-width: 0;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 13px;
  }

  .task-list-filter :deep(.art-search-bar) {
    background: transparent;
    border: 0;
    box-shadow: none;
  }

  .task-list-results {
    :deep(.el-card__body) {
      padding: 16px 18px 8px;
    }

    :deep(.el-table) {
      --el-table-header-bg-color: var(--review-canvas);
      --el-table-tr-bg-color: var(--review-surface);
      --el-table-row-hover-bg-color: var(--review-canvas);
      --el-table-border-color: var(--review-line);
      --el-table-text-color: var(--review-muted);
      --el-table-header-text-color: var(--review-muted);
    }

    :deep(.el-table--default .el-table__cell) {
      padding: 10px 0;
    }

    :deep(.el-table--small .task-company__icon) {
      width: 28px;
      height: 28px;
    }
  }

  .task-list-results__title {
    display: flex;
    flex-wrap: wrap;
    gap: 9px;
    align-items: center;

    h2 {
      font-size: 16px;
      font-weight: 700;
    }
  }

  .task-list-count {
    font-size: 12px;
    color: var(--review-muted);
    white-space: nowrap;
  }

  .task-company {
    display: flex;
    gap: 10px;
    align-items: center;
  }

  .task-company__icon {
    display: grid;
    flex: none;
    place-items: center;
    width: 35px;
    height: 35px;
    font-size: 17px;
    color: var(--review-accent);
    background: var(--review-soft);
    border-radius: 9px;
  }

  .task-company__details {
    display: grid;
    gap: 2px;
    min-width: 0;
  }

  .task-company__name {
    font-size: 14px;
    font-weight: 600;
    line-height: 1.45;
    color: var(--review-ink);
    overflow-wrap: anywhere;

    &:hover {
      color: var(--review-accent);
      text-decoration: underline;
    }
  }

  .task-company__id {
    font-size: 12px;
    color: var(--review-muted);
  }

  .task-company__status {
    display: none;
  }

  .task-row-action,
  .task-row-action:hover {
    color: var(--review-accent);
  }

  .task-row-action:hover {
    text-decoration: underline;
  }

  .task-row-arrow {
    margin-inline-start: 4px;
  }

  .task-empty {
    display: grid;
    place-items: center;
    padding: 24px 0;
  }

  @media (width <= 640px) {
    .task-list-page {
      gap: 13px;
      padding-top: 6px;
    }

    .task-list-heading {
      gap: 8px;
      align-items: flex-start;
    }

    .task-list-create {
      flex: none;
      padding-inline: 10px;
    }

    .task-company__status {
      display: inline-flex;
      margin-top: 3px;
    }

    .task-list-results :deep(.el-card__body) {
      padding: 12px 10px 6px;
    }
  }
</style>
