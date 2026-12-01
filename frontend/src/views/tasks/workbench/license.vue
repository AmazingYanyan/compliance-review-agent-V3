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
      >
        <div class="license-card-heading">
          <div><h2 id="checks-title">字段核对</h2><p>对照原图，逐项确认识别结果。</p></div>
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
            <div>
              <dt>OCR 识别值</dt>
              <dd :class="{ 'is-missing': !recognizedValue }">{{
                recognizedValue || '未提取到字段'
              }}</dd>
            </div>
            <div v-if="currentDecision">
              <dt>人工核对值</dt>
              <dd>
                {{ currentDecision.value || '已确认留空' }}
                <p v-if="currentDecision.reason" class="license-reason"
                  >拒绝原因：{{ currentDecision.reason }}</p
                >
              </dd>
            </div>
          </dl>

          <div v-if="task.status === 'ready'" class="license-decision">
            <div v-if="!rejecting" class="license-actions">
              <button
                type="button"
                class="license-button license-button--accept"
                :disabled="busy || !recognizedValue || currentDecision?.action === 'accept'"
                @click="accept"
              >
                <ElIcon aria-hidden="true"><Check /></ElIcon> 接受识别值
              </button>
              <button
                type="button"
                class="license-button license-button--reject"
                :disabled="busy"
                @click="openReject"
              >
                <ElIcon aria-hidden="true"><Close /></ElIcon>
                {{ currentDecision?.action === 'reject' ? '修改拒绝决定' : '拒绝识别值' }}
              </button>
              <p v-if="!recognizedValue" class="license-hint"
                >没有可接受的识别值。可对照原图补录，或说明原因后留空。</p
              >
            </div>
            <form v-else class="license-correction" @submit.prevent="reject">
              <p class="license-correction-intro"
                >拒绝后将用更正值保存此字段。原件没有该字段时，可留空并注明原因。</p
              >
              <label>
                <span>更正值 <small>选填</small></span>
                <input
                  ref="correctionInput"
                  v-model="correction"
                  :disabled="busy"
                  :type="selected === 'establishedOn' ? 'date' : 'text'"
                  maxlength="500"
                  placeholder="按原图录入"
                />
              </label>
              <label>
                <span>拒绝原因 <small>必填</small></span>
                <select v-model="reason" required :disabled="busy">
                  <option value="" disabled>请选择原因</option>
                  <option>识别值与原件不一致</option>
                  <option>OCR 未提取到字段</option>
                  <option>原件未载明该字段</option>
                  <option>原件模糊，无法确认</option>
                  <option value="other">其他原因</option>
                </select>
              </label>
              <label v-if="reason === 'other'" class="license-correction-note">
                <span>原因说明</span>
                <input v-model="otherReason" maxlength="500" required :disabled="busy" />
              </label>
              <div class="license-actions">
                <button
                  type="submit"
                  class="license-button license-button--reject-solid"
                  :disabled="busy"
                  >保存拒绝决定</button
                >
                <button
                  type="button"
                  class="license-button"
                  :disabled="busy"
                  @click="rejecting = false"
                  >取消</button
                >
              </div>
            </form>
          </div>
        </div>

        <p v-if="actionError" class="license-action-error" role="alert">{{ actionError }}</p>
        <footer class="license-finish">
          <p role="status">{{
            task.status === 'completed'
              ? '核对已完成，结果已入库。'
              : feedback || '每项决定会单独保存。'
          }}</p>
          <button
            v-if="task.status === 'ready'"
            type="button"
            class="license-button license-button--accept"
            :disabled="busy || rejecting || task.reviewedCount !== LICENSE_FIELDS.length"
            @click="finish"
          >
            <ElIcon aria-hidden="true"><CircleCheck /></ElIcon> 完成核对
          </button>
        </footer>
        <div class="license-field-overview">
          <h3>全部核对项</h3>
          <nav class="license-fields" aria-label="选择核对字段">
            <button
              v-for="(field, index) in LICENSE_FIELDS"
              :key="field.key"
              type="button"
              :class="{ 'is-selected': selected === field.key }"
              :aria-pressed="selected === field.key"
              :disabled="busy"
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

    <ElDialog v-model="imageOpen" title="营业执照原图" width="min(90vw, 940px)" append-to-body>
      <img
        v-if="imageUrl"
        class="license-dialog-image"
        :src="imageUrl"
        alt="营业执照原图放大预览"
      />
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
  const selected = ref<LicenseField>(LICENSE_FIELDS[0].key)
  const pointHeading = ref<HTMLHeadingElement>()
  const correctionInput = ref<HTMLInputElement>()
  const rejecting = ref(false)
  const correction = ref('')
  const reason = ref('')
  const otherReason = ref('')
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
    return decision.value ? '已更正' : '已拒绝 · 留空'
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
    rejecting.value = false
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
    if (event.key === 'Escape' && focusMode.value && !imageOpen.value && !event.defaultPrevented) {
      focusMode.value = false
    }
  }

  function openReject() {
    const prior = currentDecision.value
    correction.value = prior?.action === 'reject' ? (prior.value ?? '') : ''
    reason.value = prior?.action === 'reject' ? 'other' : ''
    otherReason.value = prior?.action === 'reject' ? (prior.reason ?? '') : ''
    rejecting.value = true
    actionError.value = ''
    nextTick(() => correctionInput.value?.focus())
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

  async function save(decision: FieldDecision) {
    if (!task.value) return
    const field = selected.value
    const revision = task.value.revision
    const firstDecision = !task.value.decisions[field]
    const label = selectedLabel.value
    if (!(await execute(() => saveLicenseField(id, field, revision, decision)))) return
    rejecting.value = false
    const result = task.value?.decisions[field]
    feedback.value = label + '：' + decisionLabel(result) + '，已保存。'
    if (firstDecision) {
      const index = LICENSE_FIELDS.findIndex((item) => item.key === field)
      const pending = [...LICENSE_FIELDS.slice(index + 1), ...LICENSE_FIELDS.slice(0, index)].find(
        (item) => !task.value?.decisions[item.key]
      )
      if (pending) {
        selectField(pending.key)
        await nextTick()
        pointHeading.value?.focus({ preventScroll: true })
      }
    }
  }

  function accept() {
    return save({ action: 'accept', value: null, reason: null })
  }

  function reject() {
    const explanation = (reason.value === 'other' ? otherReason.value : reason.value).trim()
    if (!explanation) {
      actionError.value = '请填写拒绝原因。'
      return
    }
    return save({ action: 'reject', value: correction.value.trim() || null, reason: explanation })
  }

  function finish() {
    const revision = task.value?.revision
    if (revision !== undefined) void execute(() => completeLicense(id, revision))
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

  .license-review--focus .license-source {
    top: 100px;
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

  .license-source {
    position: sticky;
    top: 112px;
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
    place-items: center;
    min-height: 180px;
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
    margin: 0 16px 12px;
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
    padding: 15px 16px 16px;
    border-top: 1px solid var(--review-line);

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

      &.is-selected {
        background: var(--review-soft);
        border-color: var(--review-accent);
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
    padding: 20px;
    margin: 0 16px;
    background: var(--review-canvas);
    border: 1px solid var(--review-line);
    border-radius: 9px;
  }

  .license-point-heading {
    margin-bottom: 14px;

    h3 {
      margin: 0;
      font-size: 21px;
      font-weight: 700;
    }
  }

  .license-point-step {
    margin: 0 0 3px;
    font-size: 12px;
    color: var(--review-muted);
  }

  .license-values {
    display: grid;
    gap: 7px;
    margin: 0 0 12px;

    > div {
      padding: 12px 14px;
      background: var(--review-surface);
      border: 1px solid var(--review-line);
      border-radius: 7px;
    }

    dt {
      font-size: 12px;
      color: var(--review-muted);
    }

    dd {
      margin: 3px 0 0;
      font-size: 18px;
      font-weight: 650;
      overflow-wrap: anywhere;
    }

    .is-missing {
      font-weight: 400;
      color: var(--review-muted);
    }
  }

  .license-reason,
  .license-hint,
  .license-finish p {
    margin: 3px 0 0;
    font-size: 12px;
    color: var(--review-muted);
    overflow-wrap: anywhere;
  }

  .license-hint {
    flex: 1 0 100%;
  }

  .license-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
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

  .license-review button:focus-visible,
  .license-review input:focus-visible,
  .license-review select:focus-visible {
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

  .license-button--reject-solid {
    color: #fff;
    background: #923c2a;
    border-color: #923c2a;
  }

  .license-button--reject-solid:hover:enabled {
    background: #783021;
    border-color: #783021;
  }

  .license-button--compact {
    min-height: 31px;
    padding: 4px 9px;
  }

  .license-mobile-source {
    display: none;
  }

  .license-correction {
    display: grid;
    gap: 9px;
    padding: 11px;
    background: var(--reject-bg);
    border: 1px solid var(--reject-line);
    border-radius: 8px;

    label {
      display: grid;
      gap: 3px;
    }

    label > span {
      font-size: 12px;
      font-weight: 650;
    }

    small {
      margin-left: 4px;
      font-weight: 400;
      color: var(--review-muted);
    }

    input,
    select {
      width: 100%;
      min-height: 35px;
      padding: 5px 8px;
      color: var(--review-ink);
      background: var(--review-surface);
      border: 1px solid var(--review-line);
      border-radius: 6px;
    }
  }

  .license-correction-intro {
    margin: 0;
    font-size: 12px;
    color: var(--reject-ink);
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

  @media (width >= 1200px) {
    .license-correction {
      grid-template-columns: repeat(2, minmax(0, 1fr));

      > p,
      > div,
      .license-correction-note {
        grid-column: 1 / -1;
      }
    }
  }

  .license-actions > .license-button {
    min-height: 44px;
    padding-inline: 16px;
    font-size: 14px;
  }

  @media (width <= 1080px) {
    .license-grid {
      grid-template-columns: minmax(0, 0.88fr) minmax(370px, 1.12fr);
    }

    .license-fields button {
      grid-template-columns: auto minmax(0, 1fr);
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

    .license-header {
      flex-wrap: wrap;
    }

    .license-point {
      padding: 14px;
    }

    .license-source {
      position: static;
    }

    .license-image-area:not(.license-image-area--actual) img {
      max-height: 300px;
    }

    .license-mobile-source {
      display: inline-flex;
    }
  }
</style>
