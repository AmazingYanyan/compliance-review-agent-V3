<template>
  <div class="license-review" :class="{ 'license-review--focus': focusMode }">
    <header class="license-header">
      <div>
        <RouterLink class="license-back" :to="{ name: 'ReviewWorkbenchEntry' }">
          <ElIcon aria-hidden="true"><ArrowLeft /></ElIcon> 返回核对工作台
        </RouterLink>
        <h1>{{ task?.companyName ?? '营业执照核对' }}</h1>
        <p v-if="task">{{ task.subject }} · {{ task.business }} · 单页营业执照</p>
      </div>
      <div class="license-header-controls">
        <span v-if="task" class="license-state" :data-state="task.status">
          {{ LICENSE_STATUS_TEXT[task.status] }}
        </span>
        <button
          v-if="task"
          type="button"
          class="license-button license-focus-toggle"
          :aria-pressed="focusMode"
          @click="focusMode = !focusMode"
        >
          <ElIcon aria-hidden="true"><component :is="focusMode ? Close : FullScreen" /></ElIcon>
          {{ focusMode ? '退出专注模式' : '专注模式' }}
        </button>
      </div>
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
          :tabindex="actualSize ? 0 : undefined"
          aria-label="营业执照图像预览"
        >
          <img v-if="imageUrl" :src="imageUrl" alt="待核对的营业执照原图" />
          <div v-else class="license-message" :role="imageError ? 'alert' : 'status'">
            <p>{{ imageError || '正在加载原图…' }}</p>
            <button v-if="imageError" type="button" class="license-button" @click="loadImage"
              >重载原图</button
            >
          </div>
        </div>
      </section>

      <section
        v-if="task.status === 'ready' || task.status === 'completed'"
        class="license-card license-checks"
        aria-labelledby="checks-title"
        @keydown="handleFieldKeys"
      >
        <div class="license-review-sticky">
          <div class="license-card-heading">
            <div
              ><h2 id="checks-title">字段核对</h2
              ><p>对照原图逐项确认，可用 ← / → 切换字段。</p></div
            >
            <button
              v-if="imageUrl"
              class="license-button license-mobile-source"
              type="button"
              @click="imageOpen = true"
              >查看原图</button
            >
            <span class="license-progress"
              ><strong>{{ task.reviewedCount }}</strong> / {{ LICENSE_FIELDS.length }} 已核对</span
            >
          </div>
          <progress
            class="license-progress-bar"
            :value="task.reviewedCount"
            :max="LICENSE_FIELDS.length"
            aria-label="字段核对进度"
          />
        </div>
        <div class="license-field-overview">
          <h3>全部核对项</h3>
          <nav class="license-fields" aria-label="选择核对字段">
            <button
              v-for="(field, index) in LICENSE_FIELDS"
              :key="field.key"
              type="button"
              :class="{ 'is-selected': selected === field.key }"
              :aria-pressed="selected === field.key"
              :data-decision="task.decisions[field.key]?.action"
              :disabled="busy || correctionOpen"
              @click="navigateToField(field.key)"
            >
              <span class="license-field-index">{{ index + 1 }}</span>
              <span class="license-field-name">{{ field.label }}</span>
              <span class="license-field-status" :data-decision="task.decisions[field.key]?.action">
                {{ decisionLabel(task.decisions[field.key]) }}
              </span>
            </button>
          </nav>
        </div>

        <div class="license-point">
          <div class="license-point-heading">
            <div>
              <p class="license-point-step"
                >第 {{ selectedIndex + 1 }} 项，共 {{ LICENSE_FIELDS.length }} 项</p
              >
              <h3 ref="pointHeading" tabindex="-1">{{ selectedLabel }}</h3>
            </div>
            <span :data-decision="currentDecision?.action" class="license-field-status">{{
              decisionLabel(currentDecision)
            }}</span>
          </div>
          <dl class="license-values">
            <dt>OCR 识别值</dt>
            <dd :class="{ 'is-missing': !recognizedValue }">{{
              recognizedValue || '未提取到字段'
            }}</dd>
            <template v-if="currentDecision?.action === 'reject'">
              <dt>人工核对值</dt>
              <dd>{{ currentDecision.value || '未填写' }}</dd>
              <dt v-if="currentDecision.reason">原因</dt>
              <dd v-if="currentDecision.reason">{{ currentDecision.reason }}</dd>
            </template>
          </dl>

          <div v-if="task.status === 'ready'" class="license-decision">
            <form v-if="correctionOpen" class="license-correction" @submit.prevent="saveCorrection">
              <label for="license-correction-value">{{
                recognizedValue ? '更正值' : '补录值'
              }}</label>
              <input
                id="license-correction-value"
                ref="correctionInput"
                v-model.trim="correctionValue"
                :disabled="busy"
                maxlength="500"
                aria-describedby="license-correction-help"
              />
              <p id="license-correction-help">
                {{ selected === 'establishedOn' ? '日期格式为 YYYY-MM-DD。' : '' }}
                值无法确认时可留空。
                {{ task.requireRejectionReason ? '本任务要求说明原因。' : '填写值后须说明原因。' }}
              </p>
              <label for="license-correction-reason">
                原因<span v-if="correctionReasonRequired">（必填）</span>
              </label>
              <textarea
                id="license-correction-reason"
                v-model.trim="correctionReason"
                :required="correctionReasonRequired"
                :disabled="busy"
                rows="2"
                maxlength="500"
              />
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
            <div v-else class="license-actions">
              <button
                v-if="recognizedValue && (!currentDecision || currentDecision.action === 'accept')"
                type="button"
                class="license-button license-button--accept"
                :class="{ 'is-selected': currentDecision?.action === 'accept' }"
                :aria-pressed="currentDecision?.action === 'accept'"
                :aria-label="currentDecision ? '已接受，再次点击撤销接受' : undefined"
                :aria-disabled="busy"
                @click="acceptOrUndo"
              >
                <ElIcon aria-hidden="true"><Check /></ElIcon>
                <span class="license-choice-label">{{
                  currentDecision ? '已接受' : '接受识别值'
                }}</span>
                <span v-if="currentDecision" class="license-undo-label" aria-hidden="true"
                  >再次点击撤销</span
                >
              </button>
              <button
                v-if="!currentDecision || currentDecision.action === 'reject'"
                type="button"
                class="license-button license-button--reject"
                :class="{ 'is-selected': currentDecision?.action === 'reject' }"
                :aria-pressed="currentDecision?.action === 'reject'"
                :aria-label="
                  currentDecision ? decisionLabel(currentDecision) + '，再次点击撤销' : undefined
                "
                :aria-disabled="busy"
                @click="rejectOrUndo"
              >
                <ElIcon aria-hidden="true"><Close /></ElIcon>
                <span class="license-choice-label">{{
                  currentDecision
                    ? decisionLabel(currentDecision)
                    : recognizedValue
                      ? '拒绝识别值'
                      : '补录或标记缺失'
                }}</span>
                <span v-if="currentDecision" class="license-undo-label" aria-hidden="true"
                  >再次点击撤销</span
                >
              </button>
            </div>
          </div>
        </div>

        <p v-if="actionError" class="license-action-error" role="alert">{{ actionError }}</p>
        <footer class="license-finish">
          <div>
            <p v-if="task.status === 'ready'" id="license-finish-hint">
              {{ remaining ? '还差 ' + remaining + ' 项待核对' : '全部字段已核对，可确认完成' }}
            </p>
            <p role="status">{{
              task.status === 'completed' ? '核对已完成，结果已入库。' : feedback
            }}</p>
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
          (canRetry
            ? '识别任务等待较久，可以重新排队。'
            : '可以先查看原图。识别完成后，这里会显示需要核对的字段。')
        }}</p>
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
    Close,
    Document,
    FullScreen,
    Picture,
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
  const imageError = ref('')
  const loadError = ref('')
  const actionError = ref('')
  const feedback = ref('')
  const busy = ref(false)
  const correctionOpen = ref(false)
  const correctionValue = ref('')
  const correctionReason = ref('')
  const correctionReasonRequired = computed(() =>
    Boolean(task.value?.requireRejectionReason || correctionValue.value)
  )
  const correctionInput = ref<HTMLInputElement>()
  const remaining = computed(() => LICENSE_FIELDS.length - (task.value?.reviewedCount ?? 0))
  const selected = ref<LicenseField>(LICENSE_FIELDS[0].key)
  const pointHeading = ref<HTMLHeadingElement>()
  const now = ref(Date.now())
  let pollTimer: number | undefined
  let loadingImage = false

  const currentDecision = computed(() => task.value?.decisions[selected.value])
  const recognizedValue = computed(() => task.value?.ocrValues[selected.value])
  const selectedIndex = computed(() =>
    LICENSE_FIELDS.findIndex((field) => field.key === selected.value)
  )
  const selectedLabel = computed(() => LICENSE_FIELDS[selectedIndex.value]?.label)
  const canRetry = computed(
    () =>
      task.value?.status === 'failed' ||
      Boolean(task.value?.retryAt && now.value >= Date.parse(task.value.retryAt))
  )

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

  async function navigateToField(key: LicenseField) {
    selectField(key)
    await nextTick()
    pointHeading.value?.focus()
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
        if (error instanceof HttpError && error.code === 409) await refresh()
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

  function acceptOrUndo() {
    if (!recognizedValue.value) return
    void saveDecision({ action: currentDecision.value ? 'undo' : 'accept' })
  }

  async function rejectOrUndo() {
    if (busy.value) return
    if (currentDecision.value) {
      void saveDecision({ action: 'undo' })
      return
    }
    correctionValue.value = ''
    correctionReason.value = ''
    actionError.value = ''
    correctionOpen.value = true
    await nextTick()
    correctionInput.value?.focus()
  }

  async function cancelCorrection() {
    correctionOpen.value = false
    await navigateToField(selected.value)
  }

  function saveCorrection() {
    if (correctionReasonRequired.value && !correctionReason.value.trim()) {
      actionError.value = '请填写原因。'
      return
    }
    void saveDecision({
      action: 'reject',
      value: correctionValue.value,
      reason: correctionReason.value
    })
  }

  async function saveDecision(decision: Parameters<typeof saveLicenseField>[3]) {
    if (task.value?.status !== 'ready') return
    const field = selected.value
    const { revision } = task.value
    const label = selectedLabel.value
    if (!(await execute(() => saveLicenseField(id, field, revision, decision)))) {
      if (currentDecision.value || task.value?.status !== 'ready') correctionOpen.value = false
      return
    }

    correctionOpen.value = false
    if (decision.action === 'undo') {
      feedback.value = `${label}：已撤销决定。`
      await navigateToField(field)
      return
    }

    feedback.value = `${label}：${decisionLabel(task.value.decisions[field])}，已保存。`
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
    --license-panel-top: 112px;
    --license-panel-height: max(350px, calc(100dvh - 240px));

    max-width: 1600px;
    padding: 15px 0 32px;
    margin: auto;
    color: var(--review-ink);
  }

  :global(html.dark .license-review) {
    --reject-ink: #ffb5a3;
    --reject-line: #8a544a;
    --reject-bg: #3e2929;
  }

  .license-header,
  .license-card-heading,
  .license-point-heading,
  .license-finish {
    display: flex;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
  }

  .license-header {
    margin: 0 0 15px;
    transition: padding var(--review-mode-duration) var(--review-mode-easing);

    h1 {
      margin: 7px 0 2px;
      font-size: clamp(23px, 3vw, 31px);
      font-weight: 700;
      overflow-wrap: anywhere;
    }

    p {
      margin: 0;
      font-size: 13px;
      color: var(--review-muted);
    }
  }

  .license-header-controls,
  .license-source-tools {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }

  .license-header-controls {
    justify-content: flex-end;
  }

  .license-focus-toggle {
    color: var(--review-accent);
  }

  .license-review--focus .license-header {
    position: sticky;
    top: 0;
    z-index: 2;
    padding: 10px 0;
    background: var(--review-canvas);
  }

  .license-review--focus {
    --license-panel-top: 100px;
    --license-panel-height: max(350px, calc(100dvh - 165px));
  }

  .license-back {
    display: inline-flex;
    gap: 5px;
    align-items: center;
    font-size: 13px;
    font-weight: 600;
    color: var(--review-accent);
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
    grid-template-columns: minmax(0, 0.84fr) minmax(440px, 1.16fr);
    gap: 14px;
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
    overflow-y: auto;
    overscroll-behavior-y: contain;
    scroll-padding-top: 95px;
    scrollbar-gutter: stable;
  }

  .license-review-sticky {
    position: sticky;
    top: 0;
    z-index: 1;
    padding-bottom: 10px;
    background: var(--review-surface);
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
    place-items: start center;
    min-height: 0;
    padding: 12px;
    overflow: auto;
    background: var(--review-canvas);
    border-top: 1px solid var(--review-line);
    border-radius: 0 0 13px 13px;

    img {
      display: block;
      max-width: 100%;
      max-height: clamp(280px, calc(100dvh - 245px), 880px);
      object-fit: contain;
    }
  }

  .license-image-area--actual {
    display: block;
    max-height: min(68dvh, 880px);

    img {
      max-width: none;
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
    width: calc(100% - 32px);
    height: 5px;
    margin: 0 16px;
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

  .license-fields {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;

    button {
      display: grid;
      grid-template-columns: auto minmax(0, 1fr) auto;
      gap: 6px;
      align-items: center;
      min-height: 42px;
      padding: 7px 9px;
      font-size: 13px;
      color: var(--review-ink);
      text-align: left;
      cursor: pointer;
      background: var(--review-surface);
      border: 1px solid var(--review-line);
      border-radius: 7px;
      transition:
        background-color 150ms ease,
        border-color 150ms ease;

      --field-highlight-bg: var(--review-active-bg);
      --field-highlight-line: var(--review-active-ink);

      &[data-decision='accept'] {
        --field-highlight-bg: var(--review-soft);
        --field-highlight-line: var(--review-accent);
      }

      &[data-decision='reject'] {
        --field-highlight-bg: var(--reject-bg);
        --field-highlight-line: var(--reject-ink);
      }

      &.is-selected,
      &:hover:enabled {
        background: var(--field-highlight-bg);
        border-color: var(--field-highlight-line);
      }
    }
  }

  .license-field-index {
    display: grid;
    place-items: center;
    width: 19px;
    height: 19px;
    font-variant-numeric: tabular-nums;
    color: var(--review-muted);
    background: var(--review-canvas);
    border-radius: 5px;
  }

  .license-field-name {
    font-weight: 600;
  }

  .license-field-status {
    font-size: 11px;
    color: var(--review-muted);
    white-space: nowrap;

    &[data-decision='accept'] {
      font-weight: 700;
      color: var(--review-accent);
    }

    &[data-decision='reject'] {
      font-weight: 700;
      color: var(--reject-ink);
    }
  }

  .license-point {
    padding: 14px;
    margin: 0 16px;
    background: var(--review-canvas);
    border: 1px solid var(--review-line);
    border-radius: 9px;
  }

  .license-point-heading {
    margin-bottom: 14px;

    h3 {
      margin: 0;
      font-size: 15px;
      font-weight: 700;
    }
  }

  .license-point-step {
    margin: 0 0 3px;
    font-size: 12px;
    color: var(--review-muted);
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

  .license-actions {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    max-width: 320px;

    .is-selected:hover .license-choice-label,
    .is-selected:focus-visible .license-choice-label,
    .license-undo-label {
      display: none;
    }

    .is-selected:hover .license-undo-label,
    .is-selected:focus-visible .license-undo-label {
      display: inline;
    }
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
    color: var(--review-ink);
    white-space: nowrap;
    cursor: pointer;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 8px;

    &:hover:enabled {
      border-color: var(--review-accent);
    }

    &:disabled {
      cursor: not-allowed;
      opacity: 0.55;
    }
  }

  .license-review button:focus-visible {
    outline: 2px solid var(--review-accent);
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

  .license-button--reject.is-selected {
    background: var(--reject-bg);
  }

  .license-button--compact {
    min-height: 31px;
    padding: 4px 9px;
  }

  .license-mobile-source {
    display: none;
  }

  .license-finish {
    padding: 13px 16px;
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
    min-height: 44px;
    padding-inline: 16px;
    font-size: 14px;
  }

  @media (prefers-reduced-motion: reduce) {
    .license-header,
    .license-source,
    .license-checks,
    .license-fields button {
      transition: none;
    }
  }

  @media (width <= 1080px) {
    .license-grid {
      grid-template-columns: minmax(0, 0.88fr) minmax(370px, 1.12fr);
    }

    .license-fields button {
      grid-template-columns: auto minmax(0, 1fr);
      row-gap: 0;
      padding-block: 3px;
      line-height: 1.35;
    }

    .license-fields .license-field-status {
      grid-column: 2;
    }
  }

  @media (width <= 800px) {
    .license-grid {
      grid-template-columns: minmax(0, 1fr);
    }

    .license-checks {
      grid-row: 1;
    }

    .license-review-sticky {
      position: static;
    }

    .license-header {
      flex-wrap: wrap;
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
      max-height: 300px;
    }

    .license-mobile-source {
      display: inline-flex;
    }
  }
</style>
