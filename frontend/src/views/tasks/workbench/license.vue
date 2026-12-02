<template>
  <div
    class="license-review"
    :class="{ 'license-review--focus': focusMode }"
    :style="{
      '--license-header-height': headerHeight + 'px',
      '--license-app-header-height': appHeaderHeight + 'px'
    }"
  >
    <header ref="pageHeader" class="license-header">
      <div class="license-context">
        <div class="license-context-line">
          <RouterLink class="license-back" :to="{ name: 'ReviewWorkbenchEntry' }">
            <ElIcon aria-hidden="true"><ArrowLeft /></ElIcon> 返回核对工作台
          </RouterLink>
          <p v-if="task" class="license-context-meta">
            {{ task.subject }} · {{ task.business }} · 单页营业执照
          </p>
        </div>
        <h1>{{ task?.companyName ?? '营业执照核对' }}</h1>
      </div>

      <section
        v-if="task"
        class="license-card license-review-summary"
        aria-labelledby="checks-title"
      >
        <div class="license-summary-top">
          <h2 id="checks-title">{{ reviewAvailable ? '字段核对' : '材料识别' }}</h2>
          <div class="license-header-controls">
            <span class="license-state" :data-state="task.status">
              {{ LICENSE_STATUS_TEXT[task.status] }}
            </span>
            <button
              type="button"
              class="license-button license-button--compact license-focus-toggle"
              :aria-pressed="focusMode"
              @click="focusMode = !focusMode"
            >
              <ElIcon aria-hidden="true"><component :is="focusMode ? Close : FullScreen" /></ElIcon>
              {{ focusMode ? '退出专注模式' : '专注模式' }}
            </button>
          </div>
        </div>

        <template v-if="reviewAvailable">
          <div class="license-summary-progress">
            <progress
              class="license-progress-bar"
              :value="task.reviewedCount"
              :max="LICENSE_FIELDS.length"
              aria-label="字段核对进度"
            />
            <span class="license-progress">
              <strong>{{ task.reviewedCount }}</strong> / {{ LICENSE_FIELDS.length }} 已核对
            </span>
          </div>
          <div class="license-summary-tools">
            <p>对照原图逐项确认，可用 ← / → 切换字段。</p>
            <button
              v-if="imageUrl"
              class="license-button license-button--compact license-mobile-source"
              type="button"
              @click="imageOpen = true"
              >查看原图</button
            >
            <button
              type="button"
              class="license-icon-action"
              aria-label="全部核对项"
              aria-controls="license-field-overview"
              :aria-expanded="compactReview ? overviewOpen : undefined"
              :disabled="busy || correctionOpen"
              @click="showOverview"
            >
              <ElIcon aria-hidden="true"><List /></ElIcon>
              <span class="license-action-tooltip" aria-hidden="true">全部核对项</span>
            </button>
          </div>
        </template>
      </section>
    </header>

    <div v-if="!task" class="license-card license-message" :role="loadError ? 'alert' : 'status'">
      <p>{{ loadError || '正在载入任务…' }}</p>
      <button v-if="loadError" class="license-button" type="button" @click="refresh"
        >重新加载</button
      >
    </div>

    <div v-else class="license-grid">
      <section class="license-card license-source" aria-labelledby="source-title">
        <div class="license-card-heading">
          <div><h2 id="source-title">执照原图</h2><p>第 1 页，共 1 页</p></div>
          <div v-if="imageUrl" class="license-source-tools">
            <button
              class="license-button license-button--compact"
              type="button"
              :aria-pressed="actualSize"
              @click="toggleImageSize"
            >
              {{ actualSize ? '适应窗口' : '原始尺寸' }}
            </button>
            <button
              class="license-button license-button--compact"
              type="button"
              @click="imageOpen = true"
            >
              <ElIcon aria-hidden="true"><ZoomIn /></ElIcon> 放大查看
            </button>
          </div>
        </div>
        <div
          ref="imagePane"
          class="license-image-area"
          :class="{ 'license-image-area--actual': actualSize }"
          :tabindex="imageOverflows ? 0 : undefined"
          :aria-describedby="imageOverflows ? 'license-image-overflow' : undefined"
          aria-label="营业执照图像预览"
        >
          <img v-if="imageUrl" :src="imageUrl" alt="待核对的营业执照原图" @load="measureImage" />
          <div v-else class="license-message" :role="imageError ? 'alert' : 'status'">
            <p>{{ imageError || '正在加载原图…' }}</p>
            <button v-if="imageError" type="button" class="license-button" @click="loadImage"
              >重载原图</button
            >
          </div>
        </div>
        <p v-if="imageOverflows" id="license-image-overflow" class="license-image-hint">
          原图超出预览区域，滚动可查看其余部分。
        </p>
      </section>

      <section
        v-if="reviewAvailable"
        class="license-card license-checks"
        aria-labelledby="checks-title"
        @keydown="handleFieldKeys"
      >
        <Transition name="review-fade">
          <div
            v-show="!compactReview || overviewOpen"
            id="license-field-overview"
            ref="fieldOverview"
            class="license-field-overview"
          >
            <h3>全部核对项</h3>
            <nav class="license-fields" aria-label="选择核对字段">
              <button
                v-for="(field, index) in LICENSE_FIELDS"
                :key="field.key"
                type="button"
                :class="{ 'is-selected': selected === field.key }"
                :aria-pressed="selected === field.key"
                :data-field-status="summaryStatus(task.decisions[field.key])"
                :aria-label="field.label + '，' + summaryStatus(task.decisions[field.key])"
                :disabled="busy || correctionOpen"
                @click="navigateToField(field.key)"
              >
                <span class="license-field-index">{{ index + 1 }}</span>
                <span class="license-field-name">{{ field.label }}</span>
                <span class="license-field-tooltip" aria-hidden="true">
                  {{ summaryStatus(task.decisions[field.key]) }}
                </span>
              </button>
            </nav>
          </div>
        </Transition>

        <div class="license-point-slot">
          <Transition name="review-fade" mode="out-in" @after-enter="focusSelectedPoint">
            <div
              :key="selected"
              class="license-point"
              :data-review-field="selected"
              :data-field-status="summaryStatus(currentDecision)"
            >
              <div class="license-point-heading">
                <h3 ref="pointHeading" tabindex="-1">{{ selectedLabel }}</h3>
                <div class="license-point-meta">
                  <span
                    class="license-point-status"
                    role="img"
                    :aria-label="decisionLabel(currentDecision)"
                  >
                    <ElIcon aria-hidden="true"><component :is="pointStatusIcon" /></ElIcon>
                  </span>
                  <p class="license-point-step"
                    >第 {{ selectedIndex + 1 }} 项，共 {{ LICENSE_FIELDS.length }} 项</p
                  >
                </div>
              </div>
              <dl class="license-values">
                <dt>OCR 识别值</dt>
                <dd :class="{ 'is-missing': !recognizedValue }">{{
                  recognizedValue || '未提取到字段'
                }}</dd>
                <template v-if="currentDecision?.reason">
                  <dt>原因</dt>
                  <dd>{{ currentDecision.reason }}</dd>
                </template>
              </dl>

              <div v-if="task.status === 'ready'" class="license-decision">
                <Transition name="review-fade" mode="out-in" @after-enter="focusDecisionForm">
                  <form
                    v-if="correctionOpen"
                    key="decision-form"
                    class="license-correction"
                    novalidate
                    @submit.prevent="saveCorrection"
                  >
                    <template v-if="!reasonOnly">
                      <label for="license-correction-value">{{
                        recognizedValue ? '更正值' : '补录值'
                      }}</label>
                      <input
                        id="license-correction-value"
                        ref="correctionInput"
                        v-model.trim="correctionValue"
                        :disabled="busy"
                        maxlength="500"
                        required
                        :aria-invalid="valueInvalid || undefined"
                        aria-describedby="license-correction-help"
                      />
                      <p id="license-correction-help" :role="valueInvalid ? 'alert' : undefined">
                        {{
                          valueInvalid
                            ? '请填写更正或补录的内容。'
                            : selected === 'establishedOn'
                              ? '日期格式为 YYYY-MM-DD。'
                              : '请按原件填写。'
                        }}
                      </p>
                    </template>
                    <label for="license-correction-reason"
                      >{{ reasonOnly ? '拒绝原因' : '原因' }}（必填）</label
                    >
                    <textarea
                      id="license-correction-reason"
                      ref="correctionReasonInput"
                      v-model.trim="correctionReason"
                      required
                      :aria-invalid="reasonInvalid || undefined"
                      :aria-describedby="
                        reasonInvalid ? 'license-correction-reason-error' : undefined
                      "
                      :disabled="busy"
                      rows="2"
                      maxlength="500"
                    />
                    <p
                      v-if="reasonInvalid"
                      id="license-correction-reason-error"
                      class="license-reason-error"
                      role="alert"
                      >请填写原因。</p
                    >
                    <div class="license-actions">
                      <button
                        type="submit"
                        class="license-button license-button--accept"
                        :disabled="busy"
                      >
                        保存决定
                      </button>
                      <button
                        type="button"
                        class="license-button"
                        :disabled="busy"
                        @click="cancelCorrection"
                      >
                        取消
                      </button>
                    </div>
                  </form>
                  <div
                    v-else-if="currentDecision"
                    key="decision-saved"
                    class="license-saved-decision"
                  >
                    <button
                      v-if="currentDecision.action === 'reject'"
                      type="button"
                      class="license-icon-action"
                      :disabled="busy"
                      :aria-label="recognizedValue ? '更正识别值' : '补录'"
                      @click="openCorrection()"
                    >
                      <ElIcon aria-hidden="true"><EditPen /></ElIcon>
                      <span class="license-action-tooltip" aria-hidden="true">{{
                        recognizedValue ? '更正识别值' : '补录'
                      }}</span>
                    </button>
                    <button
                      type="button"
                      class="license-icon-action"
                      :disabled="busy"
                      :aria-label="'撤销' + decisionLabel(currentDecision)"
                      @click="saveDecision({ action: 'undo' })"
                    >
                      <ElIcon aria-hidden="true"><RefreshLeft /></ElIcon>
                      <span class="license-action-tooltip" aria-hidden="true">撤销</span>
                    </button>
                  </div>
                  <div v-else key="decision-actions" class="license-decision-options">
                    <div class="license-actions">
                      <button
                        v-if="recognizedValue"
                        type="button"
                        class="license-button license-button--accept"
                        :aria-disabled="busy"
                        @click="saveDecision({ action: 'accept' })"
                      >
                        <ElIcon aria-hidden="true"><Check /></ElIcon> 接受
                      </button>
                      <button
                        type="button"
                        class="license-button license-button--reject"
                        :aria-disabled="busy"
                        @click="rejectField"
                      >
                        <ElIcon aria-hidden="true"><Close /></ElIcon>
                        拒绝
                      </button>
                    </div>
                  </div>
                </Transition>
              </div>
            </div>
          </Transition>
        </div>

        <Transition name="review-fade">
          <p v-if="actionError" class="license-action-error" role="alert">{{ actionError }}</p>
        </Transition>
        <footer class="license-finish">
          <div>
            <p v-if="task.status === 'ready'" id="license-finish-hint">
              {{ remaining ? '还差 ' + remaining + ' 项待核对' : '全部字段已核对，可确认完成' }}
            </p>
            <p role="status">
              <Transition name="review-fade" mode="out-in">
                <span :key="task.status === 'completed' ? 'completed' : feedback">
                  {{ task.status === 'completed' ? '核对已完成，结果已入库。' : feedback }}
                </span>
              </Transition>
            </p>
          </div>
          <button
            v-if="task.status === 'ready'"
            type="button"
            class="license-button license-button--accept"
            :disabled="busy || correctionOpen || remaining > 0"
            aria-describedby="license-finish-hint"
            @click="finish"
          >
            <ElIcon aria-hidden="true"><CircleCheck /></ElIcon> 完成核对
          </button>
        </footer>
      </section>

      <section v-else class="license-card license-wait" aria-labelledby="wait-title">
        <ElIcon class="license-wait-icon" aria-hidden="true"
          ><component :is="canRetry ? Warning : Document"
        /></ElIcon>
        <h2 id="wait-title">{{ canRetry ? '需要重新识别' : LICENSE_STATUS_TEXT[task.status] }}</h2>
        <p>{{
          task.error ||
          (task.status === 'queued'
            ? '任务已入队。等待超过 5 分钟仍未开始时，可以重新识别。'
            : '识别完成后，这里会显示需要核对的字段。')
        }}</p>
        <p v-if="task.status === 'processing' && timingHint">{{ timingHint }}</p>
        <p v-if="loadError || actionError" class="license-action-error" role="alert">{{
          actionError || loadError
        }}</p>
        <button
          v-if="canRetry"
          type="button"
          class="license-button license-button--accept"
          :disabled="busy"
          @click="retry"
          >重新识别</button
        >
        <button v-else-if="loadError" type="button" class="license-button" @click="refresh"
          >刷新进度</button
        >
      </section>
    </div>

    <ElDialog
      v-model="imageOpen"
      class="license-image-dialog"
      width="min(94vw, 980px)"
      top="5vh"
      :show-close="false"
      append-to-body
      destroy-on-close
    >
      <template #header="{ close, titleId }">
        <div class="license-dialog-header">
          <span class="license-dialog-icon" aria-hidden="true"
            ><ElIcon><Picture /></ElIcon
          ></span>
          <div class="license-dialog-meta">
            <h2 :id="titleId">营业执照原图</h2>
            <p>PNG · 第 1 页，共 1 页</p>
          </div>
          <button class="license-dialog-close" type="button" @click="close">
            <ElIcon aria-hidden="true"><Close /></ElIcon>
            关闭
          </button>
        </div>
      </template>
      <div class="license-dialog-stage" tabindex="0" aria-label="可滚动的原图预览">
        <img
          v-if="imageUrl"
          class="license-dialog-image"
          :src="imageUrl"
          alt="营业执照原图放大预览"
        />
      </div>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
  import {
    ArrowLeft,
    Check,
    CircleCheck,
    CircleClose,
    Clock,
    Close,
    Document,
    EditPen,
    FullScreen,
    List,
    Picture,
    RefreshLeft,
    Warning,
    ZoomIn
  } from '@element-plus/icons-vue'
  import { useWorktabStore } from '@/store/modules/worktab'
  import { HttpError } from '@/utils/http/error'
  import {
    completeLicense,
    getLicense,
    getLicenseImage,
    LICENSE_FIELDS,
    LICENSE_STATUS_TEXT,
    retryLicense,
    saveLicenseField,
    type FieldDecision,
    type LicenseField,
    type LicenseTask
  } from '@/api/license-tasks'

  defineOptions({ name: 'LicenseWorkbench' })

  const route = useRoute()
  const path = route.path
  const id = String(route.params.taskId)
  const worktabs = useWorktabStore()
  const controller = new AbortController()
  const task = shallowRef<LicenseTask>()
  const imageUrl = ref('')
  const imageOpen = ref(false)
  const focusMode = ref(false)
  const actualSize = ref(false)
  const imagePane = ref<HTMLElement>()
  const imageOverflows = ref(false)
  const pageHeader = ref<HTMLElement>()
  const appHeader = shallowRef<HTMLElement>()
  const headerHeight = ref(0)
  const appHeaderHeight = ref(0)
  const reviewAvailable = computed(
    () => task.value?.status === 'ready' || task.value?.status === 'completed'
  )

  function measureWorkspace() {
    headerHeight.value = pageHeader.value?.offsetHeight ?? 0
    appHeaderHeight.value = appHeader.value?.offsetHeight ?? 0
  }

  useResizeObserver([pageHeader, appHeader], measureWorkspace)
  const compactReview = useMediaQuery('(max-height: 680px)')
  const overviewOpen = ref(false)
  const fieldOverview = ref<HTMLElement>()
  const imageError = ref('')
  const loadError = ref('')
  const actionError = ref('')
  const feedback = ref('')
  const busy = ref(false)
  const correctionOpen = ref(false)
  const correctionValue = ref('')
  const correctionReason = ref('')
  const correctionReasonInput = ref<HTMLTextAreaElement>()
  const reasonInvalid = ref(false)
  const reasonOnly = ref(false)
  const valueInvalid = ref(false)
  const correctionInput = ref<HTMLInputElement>()
  const remaining = computed(() => LICENSE_FIELDS.length - (task.value?.reviewedCount ?? 0))
  const selected = ref<LicenseField>(LICENSE_FIELDS[0].key)
  const pointHeading = ref<HTMLHeadingElement>()
  let shouldFocusPoint = false
  const now = ref(Date.now())
  let pollTimer: number | undefined
  let loadingImage = false

  const currentDecision = computed(() => task.value?.decisions[selected.value])
  const pointStatusIcon = computed(() => {
    const status = summaryStatus(currentDecision.value)
    return status === '待核对' ? Clock : status === '已拒绝' ? CircleClose : CircleCheck
  })
  const recognizedValue = computed(() => task.value?.ocrValues[selected.value])
  const selectedIndex = computed(() =>
    LICENSE_FIELDS.findIndex((field) => field.key === selected.value)
  )
  const selectedLabel = computed(() => LICENSE_FIELDS[selectedIndex.value]?.label)
  const canRetry = computed(() => task.value?.status === 'failed')
  const timingHint = computed(() => {
    const startedAt = task.value?.ocrStartedAt
    const timeout = task.value?.ocrTimeoutSeconds
    if (!startedAt || !timeout) return ''
    const elapsed = Math.max(0, Math.floor((now.value - Date.parse(startedAt)) / 1000))
    const elapsedText =
      elapsed < 60 ? `${elapsed} 秒` : `${Math.floor(elapsed / 60)} 分 ${elapsed % 60} 秒`
    return `已用时 ${elapsedText}，本次 OCR 等待上限约 ${Math.ceil(timeout / 60)} 分钟。`
  })

  function measureImage() {
    const pane = imagePane.value
    imageOverflows.value = Boolean(
      imageUrl.value &&
        pane &&
        (pane.scrollHeight > pane.clientHeight + 1 || pane.scrollWidth > pane.clientWidth + 1)
    )
  }

  useResizeObserver(imagePane, measureImage)
  watch(actualSize, measureImage, { flush: 'post' })
  watch(correctionReason, (reason) => {
    if (reason) reasonInvalid.value = false
  })
  watch(correctionValue, (value) => {
    if (value) valueInvalid.value = false
  })

  function summaryStatus(decision?: FieldDecision) {
    if (!decision) return '待核对'
    return decision.action === 'reject' && !decision.value ? '已拒绝' : '已核对'
  }

  function decisionLabel(decision?: FieldDecision) {
    if (!decision) return '待核对'
    if (decision.action === 'accept') return '已接受'
    return decision.value ? '已人工录入' : '已拒绝'
  }

  function applyTask(result: LicenseTask) {
    if (controller.signal.aborted) return
    task.value = result
    worktabs.updateTabTitle(path, result.companyName)
    now.value = Date.now()
  }

  function schedulePoll() {
    window.clearTimeout(pollTimer)
    if (
      !controller.signal.aborted &&
      (task.value?.status === 'queued' || task.value?.status === 'processing')
    ) {
      pollTimer = window.setTimeout(() => {
        if (!busy.value) void refresh()
        else schedulePoll()
      }, 2200)
    }
  }

  async function refresh() {
    loadError.value = ''
    try {
      const firstLoad =
        !task.value || (task.value.status !== 'ready' && task.value.status !== 'completed')
      const result = await getLicense(id, controller.signal)
      applyTask(result)
      if (firstLoad && result.status === 'ready') {
        selected.value =
          LICENSE_FIELDS.find((field) => !result.decisions[field.key])?.key ?? selected.value
      }
      if (!imageUrl.value && !imageError.value) void loadImage()
    } catch (error) {
      if (!controller.signal.aborted)
        loadError.value = error instanceof Error ? error.message : '未能加载任务。'
    } finally {
      now.value = Date.now()
      schedulePoll()
    }
  }

  async function loadImage() {
    if (loadingImage) return
    loadingImage = true
    imageError.value = ''
    try {
      const image = await getLicenseImage(id, controller.signal)
      if (!controller.signal.aborted) imageUrl.value = URL.createObjectURL(image)
    } catch {
      if (!controller.signal.aborted) imageError.value = '原图载入失败。'
    } finally {
      loadingImage = false
    }
  }

  function selectField(key: LicenseField) {
    selected.value = key
    actionError.value = ''
  }

  function focusSelectedPoint() {
    if (
      !shouldFocusPoint ||
      pointHeading.value?.closest('[data-review-field]')?.getAttribute('data-review-field') !==
        selected.value
    )
      return
    shouldFocusPoint = false
    pointHeading.value?.focus()
  }

  async function navigateToField(key: LicenseField) {
    const changing = selected.value !== key
    shouldFocusPoint = true
    selectField(key)
    overviewOpen.value = false
    if (!changing) {
      await nextTick()
      focusSelectedPoint()
    }
  }

  async function showOverview() {
    if (compactReview.value && overviewOpen.value) {
      overviewOpen.value = false
      return
    }
    overviewOpen.value = true
    await nextTick()
    fieldOverview.value?.querySelector<HTMLButtonElement>('[aria-pressed="true"]')?.focus()
  }

  function toggleImageSize() {
    actualSize.value = !actualSize.value
    imagePane.value?.scrollTo({ left: 0, top: 0 })
  }

  function handleEscape(event: KeyboardEvent) {
    if (
      event.key === 'Escape' &&
      focusMode.value &&
      !imageOpen.value &&
      !correctionOpen.value &&
      !event.defaultPrevented
    ) {
      focusMode.value = false
    }
  }

  async function execute(operation: () => Promise<LicenseTask>) {
    if (busy.value || controller.signal.aborted) return false
    busy.value = true
    actionError.value = ''
    try {
      applyTask(await operation())
      return !controller.signal.aborted
    } catch (error) {
      if (!controller.signal.aborted) {
        actionError.value = error instanceof Error ? error.message : '操作失败，请重试。'
        if (error instanceof HttpError && [409, 422].includes(error.code)) await refresh()
      }
      return false
    } finally {
      busy.value = false
      schedulePoll()
    }
  }

  function handleFieldKeys(event: KeyboardEvent) {
    if (
      busy.value ||
      correctionOpen.value ||
      imageOpen.value ||
      event.defaultPrevented ||
      event.altKey ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey
    )
      return
    const offset = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0
    if (!offset) return
    event.preventDefault()
    const field = LICENSE_FIELDS[selectedIndex.value + offset]
    if (field) void navigateToField(field.key)
  }

  async function rejectField() {
    if (!task.value || busy.value) return
    if (task.value.requireRejectionReason) {
      openCorrection(true)
    } else {
      const field = selected.value
      await saveDecision({ action: 'reject' })
      if (
        selected.value === field &&
        !currentDecision.value &&
        task.value?.status === 'ready' &&
        task.value.requireRejectionReason
      )
        openCorrection(true)
    }
  }

  function openCorrection(onlyReason = false) {
    if (busy.value) return
    reasonOnly.value = onlyReason
    reasonInvalid.value = false
    valueInvalid.value = false
    correctionValue.value = onlyReason ? '' : (currentDecision.value?.value ?? '')
    correctionReason.value = onlyReason ? '' : (currentDecision.value?.reason ?? '')
    actionError.value = ''
    correctionOpen.value = true
  }

  function focusDecisionForm() {
    if (!correctionOpen.value) return
    if (reasonOnly.value) correctionReasonInput.value?.focus()
    else correctionInput.value?.focus()
  }

  async function cancelCorrection() {
    correctionOpen.value = false
    await navigateToField(selected.value)
  }

  async function saveCorrection() {
    if (!reasonOnly.value && !correctionValue.value.trim()) {
      valueInvalid.value = true
      await nextTick()
      correctionInput.value?.focus()
      return
    }
    if (!correctionReason.value.trim()) {
      reasonInvalid.value = true
      await nextTick()
      correctionReasonInput.value?.focus()
      return
    }
    void saveDecision({
      action: 'reject',
      value: correctionValue.value,
      reason: correctionReason.value
    })
  }

  async function saveDecision(decision: Parameters<typeof saveLicenseField>[3]) {
    if (task.value?.status !== 'ready' || busy.value) return
    const field = selected.value
    const { revision } = task.value
    const label = selectedLabel.value
    const updatingRejected =
      currentDecision.value?.action === 'reject' && decision.action === 'reject'
    if (!(await execute(() => saveLicenseField(id, field, revision, decision)))) {
      if (task.value?.status !== 'ready') correctionOpen.value = false
      return
    }

    correctionOpen.value = false
    if (decision.action === 'undo') {
      feedback.value = `${label}：已撤销决定。`
      await navigateToField(field)
      return
    }

    feedback.value = `${label}：${decisionLabel(task.value.decisions[field])}，已保存。`
    if (updatingRejected) {
      await navigateToField(field)
      return
    }
    const following = LICENSE_FIELDS.slice(selectedIndex.value + 1)
    const preceding = LICENSE_FIELDS.slice(0, selectedIndex.value)
    const next = [...following, ...preceding].find(({ key }) => !task.value?.decisions[key])
    await navigateToField(next?.key ?? field)
  }

  function finish() {
    const revision = task.value?.revision
    if (revision !== undefined && !correctionOpen.value && !remaining.value) {
      void execute(() => completeLicense(id, revision))
    }
  }

  function retry() {
    if (canRetry.value) void execute(() => retryLicense(id))
  }

  onMounted(() => {
    appHeader.value = document.getElementById('app-header') ?? undefined
    measureWorkspace()
    window.addEventListener('keydown', handleEscape)
    void refresh()
  })
  onUnmounted(() => {
    window.removeEventListener('keydown', handleEscape)
    controller.abort()
    window.clearTimeout(pollTimer)
    if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
  })
</script>

<style lang="scss" scoped>
  .license-review {
    --reject-ink: #993d2b;
    --reject-line: #e5b9ac;
    --reject-bg: #fff2ed;
    --license-columns: minmax(0, 0.84fr) minmax(440px, 1.16fr);
    --license-gap: 12px;
    --license-top: 12px;
    --license-bottom: 12px;
    --license-panel-top: calc(var(--license-app-header-height) + var(--license-gap));
    --license-panel-height: max(
      350px,
      calc(
        100dvh - var(--license-app-header-height) - var(--license-header-height) - var(
            --license-top
          ) - var(--license-gap) - var(--license-bottom)
      )
    );

    max-width: 1600px;
    padding: var(--license-top) 0 var(--license-bottom);
    margin: auto;
    color: var(--review-ink);
  }

  :global(html.dark .license-review) {
    --reject-ink: #ffb5a3;
    --reject-line: #8a544a;
    --reject-bg: #3e2929;
  }

  .license-card-heading,
  .license-point-heading,
  .license-finish {
    display: flex;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
  }

  .license-header {
    display: grid;
    grid-template-columns: var(--license-columns);
    gap: var(--license-gap);
    align-items: start;
    margin-bottom: var(--license-gap);

    h1 {
      margin: 7px 0 0;
      font-size: clamp(23px, 3vw, 31px);
      font-weight: 700;
      overflow-wrap: anywhere;
    }
  }

  .license-context {
    min-width: 0;
  }

  .license-context-line,
  .license-header-controls,
  .license-source-tools,
  .license-summary-top,
  .license-summary-progress,
  .license-summary-tools {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }

  .license-context-meta {
    min-width: 0;
    margin: 0;
    font-size: 12px;
    color: var(--review-muted);
    overflow-wrap: anywhere;
  }

  .license-review-summary {
    display: grid;
    gap: 7px;
    padding: 10px 14px;

    h2 {
      margin: 0;
      font-size: 16px;
      font-weight: 700;
    }
  }

  .license-summary-top {
    justify-content: space-between;
  }

  .license-summary-tools {
    p {
      flex: 1;
      min-width: 0;
      margin: 0;
      font-size: 12px;
      color: var(--review-muted);
    }

    .license-icon-action {
      width: 27px;
      height: 27px;
      font-size: 16px;
    }

    .license-action-tooltip {
      inset-inline: auto 0;
      top: calc(100% + 4px);
      bottom: auto;
    }
  }

  .license-review--focus .license-header {
    position: sticky;
    top: 0;
    z-index: 2;
    background: var(--review-canvas);
  }

  .license-review--focus {
    --license-panel-top: calc(var(--license-header-height) + var(--license-gap));
  }

  .license-back {
    display: inline-flex;
    gap: 5px;
    align-items: center;
    font-size: 13px;
    font-weight: 600;
    color: var(--el-color-primary);
  }

  .license-state {
    flex: none;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 700;
    color: var(--review-active-ink);
    background: var(--review-active-bg);
    border-radius: 20px;

    &[data-state='completed'] {
      color: var(--review-accent);
      background: var(--review-soft);
    }

    &[data-state='failed'] {
      color: var(--reject-ink);
      background: var(--reject-bg);
    }
  }

  .license-grid {
    display: grid;
    grid-template-columns: var(--license-columns);
    gap: var(--license-gap);
    align-items: start;
  }

  .license-card {
    min-width: 0;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 13px;
  }

  .license-source,
  .license-checks {
    position: sticky;
    top: var(--license-panel-top);
    height: var(--license-panel-height);
    min-height: 0;
    transition:
      top var(--review-mode-duration) var(--review-mode-easing),
      height var(--review-mode-duration) var(--review-mode-easing);
  }

  .license-source {
    display: flex;
    flex-direction: column;
  }

  .license-source .license-card-heading {
    flex-shrink: 0;
  }

  .license-checks {
    display: flex;
    flex-direction: column;
    padding-top: 12px;
    overflow-y: auto;
    overscroll-behavior-y: contain;
    scroll-padding-top: 12px;
    scrollbar-gutter: stable;
  }

  .license-card-heading {
    flex-wrap: wrap;
    padding: 14px 16px;

    h2 {
      margin: 0;
      font-size: 17px;
      font-weight: 700;
    }

    p {
      margin: 3px 0 0;
      font-size: 12px;
      color: var(--review-muted);
    }
  }

  .license-image-area {
    display: grid;
    flex: 1;
    grid-template-rows: minmax(0, 1fr);
    place-items: start center;
    min-height: 0;
    padding: 12px;
    overflow: auto;
    background: var(--review-canvas);
    border-top: 1px solid var(--review-line);
    border-radius: 0 0 13px 13px;

    img {
      display: block;
      width: 100%;
      height: 100%;
      min-height: 0;
      object-fit: contain;
    }
  }

  .license-image-area--actual {
    display: block;
    max-height: min(68dvh, 880px);

    img {
      width: auto;
      max-width: none;
      height: auto;
      max-height: none;
      margin-inline: auto;
    }
  }

  :global(.license-image-dialog) {
    --el-dialog-padding-primary: 14px;

    border-radius: 17px !important;
  }

  :global(.license-image-dialog .el-dialog__header) {
    padding-bottom: 10px;
  }

  :global(.license-image-dialog .el-dialog__body) {
    padding-block: 0 !important;
  }

  .license-dialog-header,
  .license-dialog-stage {
    background: var(--el-fill-color-light);
    border: 1px solid var(--el-border-color-light);
    border-radius: 12px;
  }

  .license-dialog-header {
    display: flex;
    gap: 10px;
    align-items: center;
    padding: 10px 12px;
  }

  .license-dialog-icon {
    display: grid;
    flex: none;
    place-items: center;
    width: 36px;
    height: 36px;
    font-size: 18px;
    color: var(--el-text-color-primary);
    background: var(--el-bg-color);
    border-radius: 9px;
  }

  .license-dialog-meta {
    flex: 1;
    min-width: 0;

    h2 {
      margin: 0;
      font-size: 16px;
      font-weight: 700;
      color: var(--el-text-color-primary);
    }

    p {
      margin: 2px 0 0;
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  .license-dialog-close {
    display: inline-flex;
    flex: none;
    gap: 5px;
    align-items: center;
    min-height: 38px;
    padding: 5px 10px;
    font-size: 13px;
    font-weight: 600;
    color: var(--el-text-color-primary);
    cursor: pointer;
    background: var(--el-bg-color);
    border: 1px solid var(--el-border-color);
    border-radius: 8px;
    transition:
      background-color 150ms ease,
      border-color 150ms ease;

    &:hover {
      background: var(--el-fill-color);
      border-color: var(--el-text-color-secondary);
    }

    &:focus-visible {
      outline: 2px solid var(--el-text-color-primary);
      outline-offset: 2px;
    }
  }

  .license-dialog-stage {
    max-height: calc(90dvh - 105px);
    padding: 10px;
    overflow: auto;
    overscroll-behavior: contain;
    animation: preview-in 190ms ease-out both;
  }

  @keyframes preview-in {
    from {
      opacity: 0;
      transform: translateY(4px);
    }

    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .license-dialog-stage {
      animation: none;
    }

    .license-dialog-close {
      transition: none;
    }
  }

  .license-dialog-image {
    display: block;
    width: 100%;
    height: auto;
  }

  .license-progress {
    margin-left: auto;
    font-size: 12px;
    color: var(--review-muted);
    white-space: nowrap;

    strong {
      font-size: 18px;
      color: var(--review-accent);
    }
  }

  .license-progress-bar {
    display: block;
    flex: 1;
    min-width: 80px;
    height: 5px;
    margin: 0;
    overflow: hidden;
    appearance: none;
    accent-color: var(--review-accent);
    border: 0;
    border-radius: 4px;

    &::-webkit-progress-bar {
      background: var(--review-line);
    }

    &::-webkit-progress-value {
      background: var(--review-accent);
    }

    &::-moz-progress-bar {
      background: var(--review-accent);
    }
  }

  .license-field-overview {
    padding: 0 16px 14px;

    h3 {
      margin: 0 0 10px;
      font-size: 14px;
      font-weight: 700;
    }
  }

  [data-field-status='待核对'] {
    --field-bg: color-mix(in srgb, var(--review-active-bg) 40%, var(--review-surface));
    --field-accent: var(--review-active-ink);
  }

  [data-field-status='已核对'] {
    --field-bg: color-mix(in srgb, var(--review-soft) 40%, var(--review-surface));
    --field-accent: var(--review-accent);
  }

  [data-field-status='已拒绝'] {
    --field-bg: color-mix(in srgb, var(--reject-bg) 42%, var(--review-surface));
    --field-accent: var(--reject-ink);
  }

  .license-fields {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;

    button {
      position: relative;
      display: grid;
      grid-template-columns: auto minmax(0, 1fr);
      gap: 8px;
      align-items: center;
      min-height: 42px;
      padding: 7px 9px;
      font-size: 13px;
      color: var(--review-ink);
      text-align: left;
      cursor: pointer;
      background: var(--field-bg);
      border: 1px solid var(--review-line);
      border-radius: 7px;
      transition:
        background-color 150ms ease,
        border-color 150ms ease,
        transform 150ms ease;

      &.is-selected {
        border-color: var(--field-accent);
      }

      &:hover:enabled {
        background: color-mix(in srgb, var(--field-bg), black 2%);
        border-color: var(--field-accent);
      }

      &:enabled:active {
        transform: scale(0.985);
      }

      &:is(:hover, :focus-visible) {
        z-index: 1;

        .license-field-tooltip {
          opacity: 1;
          transition-delay: 500ms;
        }
      }
    }
  }

  @media (hover: hover) and (pointer: fine) {
    .license-fields button:hover:enabled:not(:active) {
      transform: scale(1.015);
    }
  }

  .license-field-tooltip,
  .license-action-tooltip {
    position: absolute;
    inset-inline-end: 8px;
    bottom: calc(100% + 4px);
    padding: 3px 7px;
    font-size: 12px;
    color: var(--review-surface);
    white-space: nowrap;
    pointer-events: none;
    background: var(--review-ink);
    border-radius: 5px;
    opacity: 0;
    transition: opacity 150ms ease;
  }

  .license-field-index {
    display: grid;
    place-items: center;
    width: 20px;
    height: 20px;
    font-weight: 650;
    font-variant-numeric: tabular-nums;
    color: #33475d;
    background: #fff;
    border: 1px solid #e3eaf2;
    border-radius: 5px;
  }

  .license-field-name {
    font-weight: 600;
  }

  .license-point {
    padding: 14px;
    margin: 0 16px;
    background: var(--field-bg);
    border: 1px solid color-mix(in srgb, var(--field-accent), var(--field-bg) 75%);
    border-radius: 9px;
    transition: background-color 150ms ease;
  }

  .license-point-heading {
    gap: 12px;
    align-items: flex-start;
    margin-bottom: 12px;

    h3 {
      min-width: 0;
      margin: 0;
      font-size: 15px;
      font-weight: 700;
      overflow-wrap: anywhere;
    }
  }

  .license-point-meta {
    display: grid;
    flex-shrink: 0;
    gap: 3px;
    justify-items: end;
  }

  .license-point-status {
    font-size: 19px;
    line-height: 1;
    color: var(--field-accent);
  }

  .license-point-step {
    margin: 0;
    font-size: 12px;
    color: var(--review-muted);
    white-space: nowrap;
  }

  .license-values {
    padding: 9px 11px;
    margin: 0 0 11px;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 7px;

    dt {
      font-size: 13px;
      color: var(--review-muted);
    }

    dd {
      margin: 3px 0 0;
      font-size: 14px;
      font-weight: 600;
      overflow-wrap: anywhere;
    }

    .is-missing {
      font-weight: 400;
      color: var(--review-muted);
    }
  }

  .license-finish p,
  .license-correction p {
    margin: 0;
    font-size: 13px;
    color: var(--review-muted);
  }

  .review-fade-enter-active,
  .review-fade-leave-active {
    transition: opacity 160ms ease;
  }

  .review-fade-leave-active {
    pointer-events: none;
  }

  .review-fade-enter-from,
  .review-fade-leave-to {
    opacity: 0;
  }

  .license-saved-decision {
    display: flex;
    gap: 14px;
    align-items: center;
  }

  .license-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .license-values dd + dt {
    margin-top: 8px;
  }

  .license-correction {
    display: grid;
    gap: 5px;
    font-size: 13px;

    input,
    textarea {
      width: 100%;
      padding: 6px 8px;
      color: var(--review-ink);
      background: var(--review-surface);
      border: 1px solid var(--review-line);
      border-radius: 6px;

      &:focus-visible {
        outline: 2px solid var(--review-accent);
        outline-offset: 1px;
      }
    }

    textarea {
      resize: vertical;
    }

    .license-actions {
      margin-top: 5px;
    }
  }

  .license-button {
    display: inline-flex;
    gap: 6px;
    align-items: center;
    justify-content: center;
    min-height: 37px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 650;
    color: var(--el-color-primary);
    white-space: nowrap;
    cursor: pointer;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 8px;

    &:hover:enabled {
      background: var(--el-color-primary-light-9);
      border-color: var(--el-color-primary);
    }

    &:disabled {
      cursor: not-allowed;
      opacity: 0.55;
    }
  }

  .license-review button:focus-visible {
    outline: 2px solid var(--el-color-primary);
    outline-offset: 2px;
  }

  .license-button--accept {
    color: #fff;
    background: #0d6b60;
    border-color: #0d6b60;
  }

  .license-button--accept:hover:enabled {
    background: #09544c;
  }

  .license-button--reject {
    color: var(--reject-ink);
    border-color: var(--reject-line);
  }

  .license-button--reject:hover:enabled {
    background: var(--reject-bg);
    border-color: var(--reject-ink);
  }

  .license-decision-options .license-button {
    gap: 8px;
    font-weight: 650;
    border-radius: 12px;
    transition:
      background-color 150ms ease,
      border-color 150ms ease,
      box-shadow 150ms ease,
      transform 150ms ease;

    &:hover:enabled {
      transform: translateY(-1px);
    }

    &:active:enabled {
      transform: translateY(0) scale(0.97);
    }
  }

  .license-decision-options .license-button--accept {
    color: var(--review-accent);
    background: var(--review-soft);
    border-color: var(--review-line);

    &:hover:enabled {
      background: var(--review-soft);
      border-color: var(--el-color-primary);
      box-shadow: 0 3px 9px rgb(13 107 96 / 14%);
    }
  }

  .license-decision-options .license-button--reject {
    background: var(--reject-bg);
    border-color: var(--review-line);

    &:hover:enabled {
      border-color: var(--reject-ink);
      box-shadow: 0 3px 9px rgb(153 61 43 / 12%);
    }
  }

  .license-button--compact {
    min-height: 31px;
    padding: 4px 9px;
  }

  .license-mobile-source {
    display: none;
  }

  .license-finish {
    position: sticky;
    bottom: 0;
    z-index: 1;
    flex-shrink: 0;
    padding: 9px 16px;
    margin-top: auto;
    background: var(--review-surface);
    border-top: 1px solid var(--review-line);
  }

  .license-icon-action {
    position: relative;
    display: inline-grid;
    place-items: center;
    width: 32px;
    height: 32px;
    padding: 0;
    font-size: 18px;
    color: var(--el-color-primary);
    cursor: pointer;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 8px;
    transition:
      background-color 150ms ease,
      border-color 150ms ease,
      transform 150ms ease;

    &:enabled:is(:hover, :focus-visible) {
      z-index: 1;
      background: var(--el-color-primary-light-9);
      border-color: var(--el-color-primary-light-7);

      .license-action-tooltip {
        opacity: 1;
        transition-delay: 500ms;
      }
    }

    &:hover:enabled {
      transform: scale(1.06);
    }

    &:active:enabled {
      transform: scale(0.96);
    }

    &:disabled {
      cursor: default;
      opacity: 0.55;
    }
  }

  .license-action-tooltip {
    inset-inline: 0 auto;
  }

  .license-image-hint {
    flex-shrink: 0;
    padding: 5px 12px;
    margin: 0;
    font-size: 12px;
    color: var(--review-muted);
    border-top: 1px solid var(--review-line);
  }

  .license-correction .license-reason-error {
    color: var(--reject-ink);
  }

  .license-action-error {
    margin: 8px 16px 0;
    font-size: 13px;
    color: var(--reject-ink);
  }

  .license-wait,
  .license-message {
    display: grid;
    gap: 10px;
    justify-items: center;
    padding: 36px 16px;
    font-size: 14px;
    color: var(--review-muted);
    text-align: center;

    p {
      margin: 0;
    }

    h2 {
      margin: 0;
      font-size: 19px;
      font-weight: 700;
      color: var(--review-ink);
    }
  }

  .license-wait-icon {
    box-sizing: content-box;
    padding: 10px;
    font-size: 23px;
    color: var(--review-accent);
    background: var(--review-soft);
    border-radius: 12px;
  }

  .license-actions > .license-button[aria-disabled='true'] {
    cursor: wait;
    opacity: 0.65;
  }

  .license-actions > .license-button {
    min-height: 40px;
    padding-inline: 13px;
    font-size: 14px;
  }

  @media (prefers-reduced-motion: reduce) {
    .license-header,
    .license-source,
    .license-checks,
    .license-point,
    .license-icon-action,
    .license-fields button,
    .license-decision-options .license-button,
    .review-fade-enter-active,
    .review-fade-leave-active {
      transition: none;
    }

    .license-fields button:hover:enabled:not(:active),
    .license-fields button:enabled:active,
    .license-icon-action:enabled:is(:hover, :active),
    .license-decision-options .license-button:enabled:is(:hover, :active) {
      transform: none;
    }

    .license-field-tooltip,
    .license-action-tooltip {
      transition-duration: 0s;
    }
  }

  @media (width <= 1080px) {
    .license-review {
      --license-columns: minmax(0, 0.88fr) minmax(370px, 1.12fr);
    }

    .license-fields button {
      grid-template-columns: auto minmax(0, 1fr);
      row-gap: 0;
      padding-block: 3px;
      line-height: 1.35;
    }
  }

  @media (height <= 680px) and (width > 800px) {
    .license-review {
      --license-top: 6px;
      --license-bottom: 8px;
    }

    .license-card-heading {
      padding-block: 8px;
    }

    .license-point {
      padding-block: 7px;
    }

    .license-finish {
      padding-block: 5px;
    }

    .license-finish p[role='status']:empty {
      display: none;
    }
  }

  @media (width <= 800px) {
    .license-review {
      --license-columns: minmax(0, 1fr);
    }

    .license-checks {
      grid-row: 1;
    }

    .license-point {
      padding: 14px;
    }

    .license-source,
    .license-checks {
      position: static;
      height: auto;
      overflow: visible;
    }

    .license-image-area:not(.license-image-area--actual) img {
      height: auto;
      max-height: 300px;
    }

    .license-mobile-source {
      display: inline-flex;
    }
  }
</style>
