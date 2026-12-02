<!-- 核对工作台：左侧原文区（图片 / 真实 PDF / 合成页图），右侧当前页识别文字 -->
<template>
  <div class="task-workbench art-full-height">
    <!-- 任务不存在 -->
    <ElCard v-if="!task" class="art-table-card">
      <div class="task-workbench__missing">
        <ElResult icon="warning" title="任务不存在" sub-title="该任务可能已被删除或链接有误。">
          <template #extra>
            <ElButton type="primary" @click="goTaskList">返回我的任务</ElButton>
          </template>
        </ElResult>
      </div>
    </ElCard>

    <template v-else>
      <!-- 紧凑任务栏：桌面优先单行，窄屏允许换行 -->
      <div class="task-workbench__bar">
        <ElTooltip :content="task.companyName" placement="top" :disabled="!nameTruncated">
          <h2 ref="titleRef" class="task-workbench__title">{{ task.companyName }}</h2>
        </ElTooltip>
        <div class="task-workbench__tags">
          <ElTag effect="plain" size="small">{{ CUSTOMER_TYPE_TEXT[task.customerType] }}</ElTag>
          <span class="review-status" :data-status="task.status">{{
            TASK_STATUS_TEXT[task.status]
          }}</span>
          <ElTag v-if="isReadOnly" type="info" effect="plain" size="small">只读</ElTag>
        </div>
        <span class="task-workbench__meta">任务编号：{{ task.id }}</span>
        <span class="task-workbench__meta">创建时间：{{ formatTaskTime(task.createdAt) }}</span>
        <ElButton size="small" class="task-workbench__back" @click="goTaskList">
          <ElIcon>
            <ArrowLeft />
          </ElIcon>
          返回我的任务
        </ElButton>
      </div>

      <!-- 缺少公司章程 -->
      <ElAlert
        v-if="task.materials.length && !hasCharter"
        class="art-task-alert"
        type="warning"
        show-icon
        :closable="false"
        title="该任务缺少公司章程"
        description="当前为演示工作台，暂未开放材料上传。"
      />

      <!-- 材料切换：顶部 Tabs 只做材料选择，下方是一套双栏预览区 -->
      <ElCard v-if="task.materials.length" class="task-workbench__preview" shadow="never">
        <div class="task-workbench__materials">
          <h3>审查材料</h3>
          <span>{{ task.materials.length }} 份</span>
        </div>
        <ElTabs v-model="activeMaterial" class="task-workbench__tabs">
          <ElTabPane
            v-for="material in task.materials"
            :key="material.id"
            :label="material.name"
            :name="material.id"
          />
        </ElTabs>

        <div class="task-preview">
          <div class="task-preview__body">
            <!-- 原文区：工具栏 + 原件 -->
            <section class="task-preview__source">
              <div class="task-preview__toolbar">
                <div class="task-preview__heading">
                  <ElIcon aria-hidden="true"><Document /></ElIcon>
                  <h3>材料原件</h3>
                  <span class="task-preview__page">{{ pageLabel }}</span>
                </div>
                <div class="task-preview__controls">
                  <ElButton size="small" :disabled="!hasSource || pageNo <= 1" @click="prevPage">
                    上一页
                  </ElButton>
                  <ElButton
                    size="small"
                    :disabled="!hasSource || pageNo >= totalPages"
                    @click="nextPage"
                  >
                    下一页
                  </ElButton>
                  <template v-if="isPdf">
                    <ElButton size="small" :disabled="!hasSource" @click="zoomOut">缩小</ElButton>
                    <ElButton size="small" :disabled="!hasSource" @click="zoomIn">放大</ElButton>
                    <ElButton size="small" :disabled="!hasSource || isFitWidth" @click="fitWidth">
                      适应宽度
                    </ElButton>
                    <span class="task-preview__zoom">{{ zoomLabel }}</span>
                  </template>
                </div>
              </div>

              <div
                ref="imagePaneRef"
                class="task-preview__pane task-preview__pane--source"
                :class="{ 'task-preview__pane--pdf': isPdf }"
              >
                <!-- 真实 PDF：用 PDF.js 渲染 -->
                <PdfViewer
                  v-if="isPdf"
                  ref="pdfViewerRef"
                  :key="activeMaterial"
                  :source="pdfSource"
                  @page-change="handlePdfPageChange"
                  @total-change="handlePdfTotalChange"
                  @zoom-change="handlePdfZoomChange"
                  @load-error="handlePdfError"
                />
                <!-- 单张图片原件：直接显示原图 -->
                <img
                  v-else-if="isImage && imageSource"
                  class="task-preview__image"
                  :src="imageSource"
                  :alt="currentMaterial?.name ?? '材料'"
                />
                <!-- 合成页图序列：按页显示 -->
                <img
                  v-else-if="pageImage"
                  class="task-preview__image"
                  :src="pageImage"
                  :alt="`${currentMaterial?.name ?? '材料'} 第 ${pageNo} 页`"
                />
                <ElEmpty v-else description="暂无预览数据" :image-size="110" />
              </div>
            </section>

            <!-- 识别文字区：与原文区各自独立滚动 -->
            <section class="task-preview__text-col">
              <div class="task-preview__text-head">
                <div class="task-preview__heading">
                  <ElIcon aria-hidden="true"><Tickets /></ElIcon>
                  <h3>识别文字</h3>
                </div>
              </div>
              <div ref="textPaneRef" class="task-preview__pane task-preview__pane--text">
                <pre v-if="currentText" class="task-preview__text">{{ currentText }}</pre>
                <ElEmpty v-else description="暂无识别结果" :image-size="100" />
              </div>
            </section>
          </div>
        </div>
      </ElCard>

      <!-- 没有任何材料 -->
      <ElCard v-else class="art-table-card">
        <div class="task-workbench__missing">
          <ElEmpty description="该任务暂无材料。演示版暂未开放上传。" :image-size="120" />
        </div>
      </ElCard>
    </template>
  </div>
</template>

<script setup lang="ts">
  import { ArrowLeft, Document, Tickets } from '@element-plus/icons-vue'
  import { useWorktabStore } from '@/store/modules/worktab'
  import PdfViewer from '@/components/business/pdf-viewer/index.vue'
  import { getOcrPages, getPreviewSample } from '@/mock/previews'
  import {
    CUSTOMER_TYPE_TEXT,
    TASK_STATUS_TEXT,
    formatTaskTime,
    getTaskById,
    hasCharter as hasCharterMaterial
  } from '@/mock/tasks'

  defineOptions({ name: 'TaskWorkbench' })

  const route = useRoute()
  const router = useRouter()
  const worktabStore = useWorktabStore()

  /** 任务 ID 随路由变化，保证切换任务后展示对应任务 */
  const taskId = computed(() => String(route.params.taskId ?? ''))

  /** 当前任务 */
  const task = computed(() => getTaskById(taskId.value))

  /** 是否为已完成任务的只读态 */
  const isReadOnly = computed(() => task.value?.status === 'completed')

  /** 是否已上传公司章程 */
  const hasCharter = computed(() => (task.value ? hasCharterMaterial(task.value) : false))

  /** 当前选中的材料 */
  const activeMaterial = ref('')

  /** 当前页码，从 1 开始 */
  const pageNo = ref(1)

  /** PDF 总页数与缩放倍率（由 PDF 预览组件回传） */
  const pdfTotal = ref(0)
  const pdfZoom = ref(1)

  /** 原文栏 / 文字栏滚动容器 */
  const imagePaneRef = ref<HTMLElement | null>(null)
  const textPaneRef = ref<HTMLElement | null>(null)

  /** PDF 预览组件实例 */
  const pdfViewerRef = ref<InstanceType<typeof PdfViewer> | null>(null)

  /** 企业名称是否被截断（决定是否用气泡展示全称） */
  const titleRef = ref<HTMLElement | null>(null)
  const nameTruncated = ref(false)

  /** 当前选中的材料对象 */
  const currentMaterial = computed(() =>
    task.value?.materials.find((material) => material.id === activeMaterial.value)
  )

  /** 当前材料的原件格式 */
  const materialFormat = computed(() => currentMaterial.value?.format ?? 'pages')

  /** 当前材料是否为真实 PDF */
  const isPdf = computed(() => materialFormat.value === 'pdf')

  /** 当前材料是否为单张图片 */
  const isImage = computed(() => materialFormat.value === 'image')

  /** PDF / 图片原件地址 */
  const pdfSource = computed(() => (isPdf.value ? (currentMaterial.value?.source ?? '') : ''))
  const imageSource = computed(() => (isImage.value ? (currentMaterial.value?.source ?? '') : ''))

  /** 当前材料的页图样例（只有页图序列格式才有） */
  const previewSample = computed(() =>
    currentMaterial.value ? getPreviewSample(taskId.value, currentMaterial.value.id) : undefined
  )

  /** 当前材料的识别文字（按页） */
  const ocrPages = computed(() =>
    currentMaterial.value ? getOcrPages(taskId.value, currentMaterial.value.id) : undefined
  )

  /** 当前材料的总页数 */
  const totalPages = computed(() => {
    if (isPdf.value) return pdfTotal.value
    if (isImage.value) return 1
    return previewSample.value?.pages.length ?? 0
  })

  /** 当前页的页图（页图序列格式） */
  const pageImage = computed(() => previewSample.value?.pages[pageNo.value - 1]?.image)

  /** 当前页的识别文字 */
  const currentText = computed(() => {
    if (!ocrPages.value?.length) return ''
    const targetPage = isImage.value ? 1 : pageNo.value
    return ocrPages.value.find((page) => page.pageNo === targetPage)?.text ?? ''
  })

  /** 原文区是否有可显示的内容 */
  const hasSource = computed(() => {
    if (isPdf.value) return Boolean(pdfSource.value) && pdfTotal.value > 0
    if (isImage.value) return Boolean(imageSource.value)
    return Boolean(pageImage.value)
  })

  /** 页码文案 */
  const pageLabel = computed(() =>
    totalPages.value > 0 ? `第 ${pageNo.value} / ${totalPages.value} 页` : '暂无页码'
  )

  /** 缩放文案 */
  const zoomLabel = computed(() => `${Math.round(pdfZoom.value * 100)}%`)

  /** 当前是否已经是适应宽度 */
  const isFitWidth = computed(() => pdfZoom.value === 1)

  // 任务或材料变化时，确保选中项始终有效
  watch(
    task,
    (value) => {
      const ids = value?.materials.map((material) => material.id) ?? []
      activeMaterial.value = ids.includes(activeMaterial.value)
        ? activeMaterial.value
        : (ids[0] ?? '')

      // 顶部标签页标题跟随当前任务，切换任务后不残留上一条任务信息
      worktabStore.updateTabTitle(route.path, value ? value.companyName : '')
    },
    { immediate: true }
  )

  /** 企业名称被截断时允许用气泡查看全称 */
  const checkNameTruncated = () => {
    const el = titleRef.value
    nameTruncated.value = Boolean(el && el.scrollWidth > el.clientWidth)
  }

  onMounted(() => {
    checkNameTruncated()
    window.addEventListener('resize', checkNameTruncated)
  })

  onBeforeUnmount(() => {
    window.removeEventListener('resize', checkNameTruncated)
  })

  /** 重置滚动位置 */
  const resetScroll = (resetSource = true) => {
    nextTick(() => {
      if (resetSource && imagePaneRef.value) imagePaneRef.value.scrollTop = 0
      if (textPaneRef.value) textPaneRef.value.scrollTop = 0
    })
  }

  /** 切换材料：页码回到第 1 页、清空上一份材料的内容与状态 */
  watch(activeMaterial, () => {
    pageNo.value = 1
    pdfTotal.value = 0
    pdfZoom.value = 1
    resetScroll()
    nextTick(checkNameTruncated)
  })

  /** 翻页后回到当前页顶部（PDF 由组件内部滚动，不在此处理） */
  watch(pageNo, () => {
    resetScroll(!isPdf.value)
  })

  /** 上一页 */
  const prevPage = () => {
    if (pageNo.value <= 1) return
    if (isPdf.value) {
      pdfViewerRef.value?.goToPage(pageNo.value - 1)
      return
    }
    pageNo.value -= 1
  }

  /** 下一页 */
  const nextPage = () => {
    if (pageNo.value >= totalPages.value) return
    if (isPdf.value) {
      pdfViewerRef.value?.goToPage(pageNo.value + 1)
      return
    }
    pageNo.value += 1
  }

  /** 放大 */
  const zoomIn = () => pdfViewerRef.value?.zoomIn()

  /** 缩小 */
  const zoomOut = () => pdfViewerRef.value?.zoomOut()

  /** 恢复适应宽度 */
  const fitWidth = () => pdfViewerRef.value?.fitWidth()

  /** PDF 滚动或翻页导致的当前页变化 */
  const handlePdfPageChange = (page: number) => {
    pageNo.value = page
  }

  /** PDF 总页数就绪 */
  const handlePdfTotalChange = (total: number) => {
    pdfTotal.value = total
  }

  /** PDF 缩放变化 */
  const handlePdfZoomChange = (zoom: number) => {
    pdfZoom.value = zoom
  }

  /** PDF 加载失败：左侧给出提示，仍可切回其它材料 */
  const handlePdfError = (message: string) => {
    pdfTotal.value = 0
    console.warn('[TaskWorkbench] PDF 加载失败', message)
  }

  /**
   * 返回我的任务
   */
  const goTaskList = () => {
    router.push({ name: 'TaskList' })
  }
</script>

<style lang="scss" scoped>
  .task-workbench {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-height: 0;
  }

  /* ---------- 紧凑任务栏 ---------- */
  .task-workbench__bar {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    padding: 10px 14px;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 12px;
  }

  .task-workbench__title {
    max-width: 280px;
    margin: 0;
    overflow: hidden;
    font-size: 16px;
    font-weight: 600;
    color: var(--review-ink);
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .task-workbench__tags {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
  }

  .task-workbench__meta {
    font-size: 12px;
    color: var(--review-muted);
    white-space: nowrap;
  }

  .task-workbench__back {
    margin-left: auto;
  }

  .task-workbench__missing {
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px 0;
  }

  /* ---------- 双栏预览 ---------- */
  .task-workbench__preview {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-height: 0;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 13px;

    :deep(.el-card__body) {
      display: flex;
      flex: 1;
      flex-direction: column;
      min-height: 0;
      padding: 14px;
      overflow: hidden;
    }
  }

  .task-workbench__materials {
    display: flex;
    gap: 9px;
    align-items: center;
    font-size: 12px;
    color: var(--review-muted);

    h3 {
      font-size: 14px;
      font-weight: 700;
      color: var(--review-ink);
    }
  }

  .task-workbench__tabs {
    flex: none;

    :deep(.el-tabs__header) {
      margin-bottom: 12px;
    }

    :deep(.el-tabs__nav-wrap::after) {
      height: 1px;
      background: var(--review-line);
    }

    :deep(.el-tabs__item) {
      padding-inline: 13px;
    }
  }

  .task-preview {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-height: 0;
  }

  .task-preview__body {
    display: grid;
    flex: 1;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 12px;
    min-height: 0;
  }

  .task-preview__source,
  .task-preview__text-col {
    display: flex;
    flex-direction: column;
    min-height: 0;
    overflow: hidden;
    border: 1px solid var(--review-line);
    border-radius: 10px;
  }

  .task-preview__toolbar,
  .task-preview__text-head {
    display: flex;
    flex: none;
    gap: 7px;
    align-items: center;
    min-height: 42px;
    padding: 6px 10px;
    background: var(--review-surface);
    border-bottom: 1px solid var(--review-line);
  }

  .task-preview__toolbar {
    flex-wrap: wrap;
    justify-content: space-between;
  }

  .task-preview__heading {
    display: flex;
    gap: 6px;
    align-items: center;
    color: var(--review-accent);

    h3 {
      font-size: 13px;
      font-weight: 700;
      color: var(--review-ink);
      white-space: nowrap;
    }
  }

  .task-preview__page,
  .task-preview__zoom {
    font-size: 12px;
    font-variant-numeric: tabular-nums;
    color: var(--review-muted);
    white-space: nowrap;
  }

  .task-preview__controls {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    align-items: center;

    :deep(.el-button) {
      padding-inline: 6px;
      margin-inline: 0;
    }
  }

  /* 两栏各自独立滚动，占满剩余视口高度 */
  .task-preview__pane {
    flex: 1;
    min-height: 0;
    padding: 12px;
    overflow: auto;
    background: var(--review-canvas);
  }

  /* PDF 由组件内部滚动，外层不再滚动 */
  .task-preview__pane--pdf {
    padding: 0;
    overflow: hidden;
  }

  .task-preview__pane--source {
    text-align: center;
  }

  .task-preview__pane--text {
    padding: 16px;
    background: var(--review-surface);
  }

  .task-preview__image {
    display: block;
    width: 100%;
    height: auto;
  }

  .task-preview__text {
    margin: 0;
    font-family: inherit;
    font-size: 13px;
    line-height: 1.8;
    color: var(--review-ink);
    word-break: break-word;
    white-space: pre-wrap;
  }

  /* 窄屏：上下布局，避免整页横向溢出 */
  @media (width <= 768px) {
    .task-workbench__title {
      max-width: 100%;
    }

    .task-workbench__back {
      margin-left: 0;
    }

    .task-preview__body {
      grid-template-columns: minmax(0, 1fr);
      overflow-y: auto;
    }

    .task-preview__pane {
      flex: none;
      height: 320px;
      overflow: auto;
    }

    .task-preview__pane--pdf {
      height: 60vh;
    }
  }
</style>
