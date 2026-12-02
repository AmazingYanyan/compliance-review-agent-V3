<template>
  <main
    class="configuration-page"
    :style="{ '--configuration-header-offset': headerOffset + 'px' }"
  >
    <ReviewPageHeader title="系统配置" icon="ri:settings-4-line" />

    <div v-if="loadError" class="configuration-state" role="alert">
      <p>{{ loadError }}</p>
      <ElButton :loading="loading" @click="load">重新加载</ElButton>
    </div>
    <div v-else-if="!configuration" class="configuration-state" role="status"
      >正在加载系统配置…</div
    >

    <div v-else class="configuration-layout">
      <nav class="configuration-nav" aria-label="配置分类">
        <button
          v-for="section in configuration.sections"
          :key="section.key"
          type="button"
          class="configuration-nav__item"
          :aria-current="section.key === activeSection?.key ? 'true' : undefined"
          @click="activeKey = section.key"
        >
          <ArtSvgIcon :icon="section.icon" aria-hidden="true" />
          <span>{{ section.label }}</span>
          <span
            v-if="sectionIsDirty(section)"
            class="configuration-nav__dot"
            aria-label="有未保存修改"
          ></span>
        </button>
      </nav>

      <form v-if="activeSection" class="configuration-card" novalidate @submit.prevent="save">
        <div
          ref="panel"
          class="configuration-panel"
          :class="{ 'is-switching': panelHeight > 0, 'is-resizing': panelResizing }"
          :style="panelHeight ? { height: panelHeight + 'px' } : undefined"
        >
          <Transition
            name="configuration-fade"
            mode="out-in"
            @before-leave="holdPanelHeight"
            @enter="resizePanel"
            @after-enter="releasePanelHeight"
          >
            <div :key="activeSection.key">
              <header class="configuration-card__heading">
                <h2>{{ activeSection.label }}</h2>
                <p>{{ activeSection.description }}</p>
              </header>

              <fieldset :disabled="saving || loading" class="configuration-fields">
                <section
                  v-for="field in activeSection.fields"
                  :key="field.key"
                  class="configuration-field"
                >
                  <div class="configuration-field__heading">
                    <div>
                      <h3
                        v-if="field.kind !== 'checklist' || field.label !== activeSection.label"
                        :id="'setting-label-' + field.key"
                        >{{ field.label }}</h3
                      >
                      <p :id="'setting-help-' + field.key">{{ field.description }}</p>
                    </div>
                    <ElButton
                      v-if="
                        (field.overridden || field.key in changes) && changes[field.key] !== null
                      "
                      link
                      type="primary"
                      native-type="button"
                      :disabled="saving || loading"
                      :aria-label="'恢复默认：' + field.label"
                      @click="reset(field)"
                    >
                      恢复默认
                    </ElButton>
                    <span v-else-if="changes[field.key] === null" class="configuration-source"
                      >待恢复默认</span
                    >
                  </div>

                  <div v-if="field.kind === 'toggle'" class="configuration-toggle">
                    <ElSwitch
                      :model-value="values[field.key] === true"
                      :aria-label="field.label"
                      :disabled="saving || loading"
                      @update:model-value="update(field, $event === true)"
                    />
                    <span>{{ values[field.key] ? '已开启' : '已关闭' }}</span>
                  </div>

                  <div v-else-if="field.kind === 'number'" class="configuration-number">
                    <input
                      type="number"
                      :value="values[field.key]"
                      :min="field.minimum"
                      :max="field.maximum"
                      step="1"
                      :aria-labelledby="'setting-label-' + field.key"
                      :aria-describedby="'setting-help-' + field.key"
                      required
                      @input="updateNumber(field, $event)"
                    />
                    <span>{{ field.unit }} · {{ field.minimum }}–{{ field.maximum }}</span>
                  </div>

                  <div v-else class="configuration-checklist">
                    <div class="configuration-tree-actions">
                      <ChecklistAction
                        v-if="countNodes(checklistValue(field).businesses) <= 300"
                        icon="ri:arrow-down-s-line"
                        label="全部展开"
                        hint="全部展开"
                        @click="setExpansion(true)"
                      />
                      <ChecklistAction
                        icon="ri:arrow-up-s-line"
                        label="全部收起"
                        hint="全部收起"
                        @click="setExpansion(false)"
                      />
                      <button v-if="deletions.length" type="button" @click="undoRemoval(field)">
                        撤销移除「{{ deletions.at(-1)?.node.name || '未命名节点' }}」
                      </button>
                      <button
                        type="button"
                        class="configuration-checklist-guide"
                        :aria-expanded="guideOpen"
                        @click="guideOpen = !guideOpen"
                        >填写说明</button
                      >
                    </div>
                    <ChecklistDisclosure :open="guideOpen">
                      <div class="configuration-checklist-guide__content">
                        同名节点在各分支独立。简介可供后续识别模型使用，当前营业执照 OCR
                        不读取简介。
                      </div>
                    </ChecklistDisclosure>
                    <ChecklistLevel
                      :key="treeVersion"
                      :nodes="checklistValue(field).businesses"
                      :depth="0"
                      :ancestors="[]"
                      :path="[]"
                      :parent-keys="[]"
                      :invalid-path="invalidPath"
                      :expand-all="expandAll"
                      :max-siblings="field.maxSiblings"
                      :disabled="saving || loading"
                      @update:nodes="update(field, { businesses: $event })"
                      @remove="removeBranch(field, $event)"
                      @describe="openDescription(field, $event)"
                    />
                  </div>
                </section>
              </fieldset>
            </div>
          </Transition>
        </div>

        <footer class="configuration-footer">
          <div
            v-if="saveError"
            id="configuration-save-error"
            class="configuration-error"
            role="alert"
          >
            {{ saveError }}
            <ElButton v-if="conflict" text native-type="button" :loading="loading" @click="load">
              放弃草稿并重新加载
            </ElButton>
          </div>
          <div class="configuration-status" role="status">
            <strong v-if="dirtyCount">{{ dirtyCount }} 项配置待保存</strong>
            <strong v-else-if="saved">配置已保存</strong>
            <span
              >当前生效：{{
                overriddenCount ? `${overriddenCount} 项自定义配置` : '默认配置'
              }}</span
            >
            <span v-if="configuration.updatedAt">
              上次保存：{{ formatTimestamp(configuration.updatedAt) }} ·
              {{ configuration.updatedBy }}
            </span>
            <span v-if="impactNotice">{{ impactNotice }}</span>
          </div>
          <div class="configuration-actions">
            <ElButton
              :disabled="!dirtyCount || saving || loading"
              native-type="button"
              @click="discard"
            >
              放弃全部草稿
            </ElButton>
            <ElButton
              type="primary"
              native-type="submit"
              :disabled="!dirtyCount || conflict || loading"
              :loading="saving"
            >
              保存全部修改
            </ElButton>
          </div>
        </footer>
      </form>
    </div>
    <ChecklistDescriptionDialog
      v-model:open="descriptionOpen"
      :path="descriptionPath"
      :name="descriptionTarget?.target.node.name || '未命名检查项'"
      :description="descriptionValue"
      @apply="applyDescription"
    />
  </main>
</template>

<script setup lang="ts">
  import ReviewPageHeader from '@/components/business/review-page-header/index.vue'
  import { onBeforeRouteLeave } from 'vue-router'
  import { ElMessageBox } from 'element-plus'
  import {
    getSystemConfiguration,
    saveSystemConfiguration,
    type ConfigurationSection,
    type ChecklistNode,
    type ReviewChecklist,
    type SettingField,
    type SettingValue,
    type SystemConfiguration
  } from '@/api/system-configuration'
  import ChecklistLevel from './ChecklistLevel.vue'
  import ChecklistAction from './ChecklistAction.vue'
  import ChecklistDescriptionDialog from './ChecklistDescriptionDialog.vue'
  import ChecklistDisclosure from './ChecklistDisclosure.vue'
  import { HttpError } from '@/utils/http/error'
  import {
    checklistExpansionKey,
    countNodes,
    childrenOf,
    licenseChoices,
    nodeKey,
    replaceNode,
    updateSiblings
  } from './checklist-editor'

  defineOptions({ name: 'SystemConfiguration' })

  const configuration = shallowRef<SystemConfiguration>()
  const values = reactive<Record<string, SettingValue | undefined>>({})
  const changes = reactive<Record<string, SettingValue | null>>({})
  const activeKey = ref('')
  const panel = ref<HTMLElement>()
  const panelHeight = ref(0)
  const panelResizing = ref(false)

  function holdPanelHeight(element: Element) {
    panelHeight.value =
      panel.value?.getBoundingClientRect().height ?? element.getBoundingClientRect().height
    panelResizing.value = false
  }

  function resizePanel(element: Element) {
    panelResizing.value = true
    panelHeight.value = element.getBoundingClientRect().height
  }

  function releasePanelHeight() {
    panelResizing.value = false
    panelHeight.value = 0
  }
  const headerOffset = ref(0)
  let headerObserver: ResizeObserver | undefined
  const loading = ref(false)
  const saving = ref(false)
  const saved = ref(false)
  const loadError = ref('')
  const saveError = ref('')
  const conflict = ref(false)
  const invalidPath = ref<number[]>()
  const treeVersion = ref(0)
  const expanded = reactive(new Set<number>())
  const collapsed = reactive(new Set<number>())
  provide(checklistExpansionKey, { expanded, collapsed })
  const expandAll = ref(false)
  const impactNotice = ref('')
  type ChecklistField = Extract<SettingField, { kind: 'checklist' }>
  type ChecklistTarget = { parentKeys: number[]; node: ChecklistNode; ancestors: string[] }
  const guideOpen = ref(false)
  const descriptionOpen = ref(false)
  const descriptionTarget = shallowRef<{ field: ChecklistField; target: ChecklistTarget }>()
  const descriptionPath = computed(() => {
    const target = descriptionTarget.value?.target
    return target?.ancestors.join(' / ') ?? ''
  })
  const descriptionValue = computed(() => {
    const node = descriptionTarget.value?.target.node
    return node && 'description' in node ? node.description : ''
  })

  function openDescription(field: ChecklistField, target: ChecklistTarget) {
    descriptionTarget.value = { field, target }
    descriptionOpen.value = true
  }

  function applyDescription(description: string) {
    if (!descriptionTarget.value) return
    const { field, target } = descriptionTarget.value
    if (description === descriptionValue.value) return
    const businesses = updateSiblings(
      checklistValue(field).businesses,
      target.parentKeys,
      (siblings) =>
        siblings.map((node) =>
          nodeKey(node) === nodeKey(target.node) && 'description' in node
            ? replaceNode(node, { ...node, description })
            : node
        )
    )
    update(field, { businesses })
  }

  type Deletion = ChecklistTarget & { index: number; nextKey?: number }
  const deletions = shallowRef<Deletion[]>([])
  const overriddenCount = computed(
    () =>
      configuration.value?.sections
        .flatMap((section) => section.fields)
        .filter((field) => field.overridden).length ?? 0
  )
  const controller = new AbortController()
  const dirtyCount = computed(() => Object.keys(changes).length)
  const activeSection = computed(() =>
    configuration.value?.sections.find((section) => section.key === activeKey.value)
  )

  function apply(data: SystemConfiguration) {
    configuration.value = data
    if (!data.sections.some((section) => section.key === activeKey.value)) {
      activeKey.value = data.sections[0]?.key ?? ''
    }
    discard()
  }

  function setExpansion(expand: boolean) {
    invalidPath.value = undefined
    expandAll.value = expand
    expanded.clear()
    collapsed.clear()
  }

  function resetTree() {
    deletions.value = []
    invalidPath.value = undefined
    setExpansion(false)
    treeVersion.value++
  }

  function discard() {
    resetTree()
    impactNotice.value = ''
    for (const key of Object.keys(changes)) delete changes[key]
    for (const section of configuration.value?.sections ?? []) {
      for (const field of section.fields) values[field.key] = field.value
    }
    saved.value = false
    if (!conflict.value) saveError.value = ''
  }

  async function load() {
    loading.value = true
    loadError.value = ''
    try {
      const data = await getSystemConfiguration(controller.signal)
      conflict.value = false
      apply(data)
    } catch (error) {
      if (controller.signal.aborted) return
      const message = error instanceof Error ? error.message : '无法加载系统配置。'
      if (configuration.value) saveError.value = message
      else loadError.value = message
    } finally {
      loading.value = false
    }
  }

  function update(field: SettingField, value: SettingValue | undefined) {
    values[field.key] = value
    if (field.kind === 'checklist') invalidPath.value = undefined
    impactNotice.value = ''
    saved.value = false
    if (!conflict.value) saveError.value = ''
    if (JSON.stringify(value) === JSON.stringify(field.value)) delete changes[field.key]
    else changes[field.key] = value ?? Number.NaN
  }

  function reset(field: SettingField) {
    update(field, field.defaultValue)
    if (field.kind === 'checklist') resetTree()
    if (field.overridden) changes[field.key] = null
  }

  function sectionIsDirty(section: ConfigurationSection) {
    return section.fields.some((field) => field.key in changes)
  }

  function updateNumber(field: SettingField, event: Event) {
    const input = event.target as HTMLInputElement
    update(field, input.value ? input.valueAsNumber : undefined)
  }

  function checklistValue(field: Extract<SettingField, { kind: 'checklist' }>) {
    return values[field.key] as ReviewChecklist
  }

  function removalDraft(list: ReviewChecklist, target: ChecklistTarget) {
    let deleted: Deletion | undefined
    const businesses = updateSiblings(list.businesses, target.parentKeys, (siblings) => {
      const index = siblings.findIndex((node) => nodeKey(node) === nodeKey(target.node))
      if (index < 0) return siblings
      deleted = {
        ...target,
        node: siblings[index],
        index,
        nextKey: siblings[index + 1] ? nodeKey(siblings[index + 1]) : undefined
      }
      return siblings.filter((_, position) => position !== index)
    })
    return { list: { businesses }, deleted }
  }

  async function removeBranch(field: ChecklistField, target: ChecklistTarget) {
    const before = checklistValue(field)
    const draft = removalDraft(before, target)
    if (!draft.deleted) return
    const descendants = countNodes(childrenOf(draft.deleted.node))
    const remaining = licenseChoices(draft.list)
    const lost = [...licenseChoices(before)].filter(([key]) => !remaining.has(key))
    if (descendants || lost.length) {
      const path = [...target.ancestors, draft.deleted.node.name.trim() || '未命名节点'].join(' / ')
      const examples = lost
        .slice(0, 3)
        .map(([, name]) => name)
        .join('、')
      const message = [
        `将从草稿移除「${path}」。`,
        descendants ? `同时移除 ${descendants} 个下级节点。` : '',
        lost.length
          ? `保存后新建营业执照任务将少 ${lost.length} 个组合：${examples}${lost.length > 3 ? '等' : ''}。`
          : ''
      ].join('')
      try {
        await ElMessageBox.confirm(message, '确认移除', {
          type: 'warning',
          confirmButtonText: '移除',
          cancelButtonText: '取消',
          closeOnClickModal: false
        })
      } catch {
        return
      }
      if (before !== checklistValue(field)) return
    }
    update(field, draft.list)
    deletions.value = [...deletions.value, draft.deleted]
  }

  function undoRemoval(field: ChecklistField) {
    const deletion = deletions.value.at(-1)
    if (!deletion) return
    let restored = false
    const businesses = updateSiblings(
      checklistValue(field).businesses,
      deletion.parentKeys,
      (siblings) => {
        const name = deletion.node.name.trim().toLowerCase()
        if (
          siblings.length >= field.maxSiblings ||
          (name && siblings.some((node) => node.name.trim().toLowerCase() === name))
        )
          return siblings
        const anchor = siblings.findIndex((node) => nodeKey(node) === deletion.nextKey)
        const index = anchor < 0 ? Math.min(deletion.index, siblings.length) : anchor
        restored = true
        return [...siblings.slice(0, index), deletion.node, ...siblings.slice(index)]
      }
    )
    if (!restored) {
      saveError.value = '当前分支有同名节点、已达数量上限或已被移除，无法撤销这次移除。'
      return
    }
    update(field, { businesses })
    deletions.value = deletions.value.slice(0, -1)
  }

  function validateChecklist(list: ReviewChecklist, maxNodes: number) {
    function findProblem(
      nodes: ChecklistNode[],
      path: string,
      positions: number[]
    ): { message: string; path?: number[] } | undefined {
      const names = new Set<string>()
      for (const [index, node] of nodes.entries()) {
        const name = node.name.trim()
        const target = [...positions, index]
        const normalized = name.toLowerCase()
        if (!name) return { message: `请填写「${path}」下所有节点的名称。`, path: target }
        if (names.has(normalized))
          return { message: `「${path}」下的「${name}」名称重复。`, path: target }
        names.add(normalized)
        const problem = findProblem(childrenOf(node), `${path} / ${name}`, target)
        if (problem) return problem
      }
    }
    return (
      findProblem(list.businesses, '检查清单', []) ||
      (countNodes(list.businesses) > maxNodes
        ? { message: `检查清单最多可保存 ${maxNodes} 个节点。` }
        : undefined)
    )
  }

  function configuredChoices(data: SystemConfiguration) {
    const field = data.sections
      .flatMap((section) => section.fields)
      .find((item) => item.kind === 'checklist')
    return licenseChoices(field?.value)
  }

  function describeImpact(previous: SystemConfiguration, current: SystemConfiguration) {
    const before = configuredChoices(previous)
    const after = configuredChoices(current)
    const increased = [...after.keys()].filter((key) => !before.has(key))
    const reduced = [...before.keys()].filter((key) => !after.has(key))
    const format = (keys: string[], choices: Map<string, string>) =>
      keys
        .slice(0, 3)
        .map((key) => choices.get(key))
        .join('、') + (keys.length > 3 ? `等 ${keys.length} 个` : '')
    const changes = [
      increased.length ? '新增 ' + format(increased, after) : '',
      reduced.length ? '移除 ' + format(reduced, before) : ''
    ].filter(Boolean)
    return changes.length ? '新建营业执照任务可选组合：' + changes.join('；') : ''
  }

  function validateChanges() {
    for (const section of configuration.value?.sections ?? []) {
      for (const field of section.fields) {
        const value = changes[field.key]
        if (value === null || value === undefined) continue
        let problem: string | undefined
        if (
          field.kind === 'number' &&
          (typeof value !== 'number' ||
            !Number.isInteger(value) ||
            value < field.minimum ||
            value > field.maximum)
        ) {
          problem = `「${field.label}」须填写 ${field.minimum} 到 ${field.maximum} 之间的整数。`
        } else if (field.kind === 'checklist') {
          const invalid = validateChecklist(checklistValue(field), field.maxNodes)
          problem = invalid?.message
          invalidPath.value = invalid?.path
        }
        if (problem) {
          activeKey.value = section.key
          saveError.value = problem
          return false
        }
      }
    }
    return true
  }

  async function save() {
    if (
      !configuration.value ||
      saving.value ||
      conflict.value ||
      !dirtyCount.value ||
      !validateChanges()
    )
      return
    saving.value = true
    saveError.value = ''
    try {
      const previous = configuration.value
      const data = await saveSystemConfiguration(previous.revision, { ...changes })
      apply(data)
      impactNotice.value = describeImpact(previous, data)
      saved.value = true
    } catch (error) {
      conflict.value = error instanceof HttpError && error.code === 409
      saveError.value = error instanceof Error ? error.message : '保存失败，请重试。'
    } finally {
      saving.value = false
    }
  }

  function formatTimestamp(value: string) {
    return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(
      new Date(value)
    )
  }

  function confirmUnload(event: BeforeUnloadEvent) {
    if (dirtyCount.value) event.preventDefault()
  }

  onBeforeRouteLeave(() => {
    if (saving.value) return false
    return dirtyCount.value === 0 || window.confirm('系统配置有未保存的修改，确定离开？')
  })
  onMounted(() => {
    const header = document.getElementById('app-header')
    if (header) {
      const measureHeader = () => {
        headerOffset.value = header.offsetHeight
      }
      measureHeader()
      headerObserver = new ResizeObserver(measureHeader)
      headerObserver.observe(header)
    }
    window.addEventListener('beforeunload', confirmUnload)
    void load()
  })
  onUnmounted(() => {
    headerObserver?.disconnect()
    controller.abort()
    window.removeEventListener('beforeunload', confirmUnload)
  })
</script>

<style scoped lang="scss">
  .configuration-page {
    max-width: 1080px;
    padding: 18px 0 40px;
    margin: 0 auto;
    color: var(--review-ink, var(--el-text-color-primary));
  }

  .configuration-field__heading,
  .configuration-number,
  .configuration-toggle,
  .configuration-footer,
  .configuration-actions {
    display: flex;
    gap: 12px;
    align-items: center;
  }

  .configuration-tree-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    margin-bottom: 8px;

    > button:not(.checklist-action) {
      padding: 2px 0;
      font-size: 13px;
      color: var(--el-text-color-regular);
      cursor: pointer;
      background: none;
      border: 0;

      &:hover:not(:disabled),
      &:focus-visible {
        color: var(--el-color-primary);
        text-decoration: underline;
        text-underline-offset: 3px;
      }
    }
  }

  .configuration-checklist-guide {
    margin-inline-start: auto;
  }

  .configuration-checklist-guide__content {
    padding: 8px 10px;
    margin-bottom: 8px;
    font-size: 13px;
    color: var(--el-text-color-regular);
    background: var(--el-fill-color-light);
    border-radius: 6px;
  }

  .configuration-panel {
    min-width: 0;

    &.is-switching {
      overflow: clip;
    }

    &.is-resizing {
      transition: height 200ms cubic-bezier(0.2, 0.65, 0.35, 1);
    }
  }

  .configuration-fade-enter-active,
  .configuration-fade-leave-active {
    transition: opacity 200ms ease;
  }

  .configuration-fade-leave-active {
    pointer-events: none;
  }

  .configuration-fade-enter-from,
  .configuration-fade-leave-to {
    opacity: 0;
  }

  @media (prefers-reduced-motion: reduce) {
    .configuration-panel.is-resizing,
    .configuration-fade-enter-active,
    .configuration-fade-leave-active {
      transition: none;
    }
  }

  .configuration-layout {
    display: grid;
    grid-template-columns: 192px minmax(0, 1fr);
    gap: 20px;
    align-items: start;
  }

  .configuration-nav,
  .configuration-card,
  .configuration-state {
    background: var(--default-box-color);
    border: 1px solid var(--el-border-color-light);
    border-radius: 12px;
  }

  .configuration-nav {
    position: sticky;
    top: calc(var(--configuration-header-offset) + 10px);
    z-index: 3;
    display: grid;
    gap: 3px;
    padding: 7px;
  }

  .configuration-nav__item {
    display: flex;
    gap: 10px;
    align-items: center;
    min-width: 0;
    min-height: 44px;
    padding: 8px 11px;
    font-size: 14px;
    color: var(--el-text-color-regular);
    text-align: left;
    cursor: pointer;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;

    .art-svg-icon {
      flex-shrink: 0;
      font-size: 18px;
    }

    &:hover {
      background: var(--el-fill-color-light);
    }

    &[aria-current='true'] {
      font-weight: 650;
      color: var(--el-color-primary);
      background: var(--el-color-primary-light-9);
      border-color: var(--el-color-primary-light-8);
    }
  }

  .configuration-nav__dot {
    flex-shrink: 0;
    width: 7px;
    height: 7px;
    margin-left: auto;
    background: var(--el-color-primary);
    border-radius: 50%;
  }

  .configuration-card__heading,
  .configuration-field,
  .configuration-footer {
    padding: 20px 26px;
  }

  .configuration-card__heading {
    h2 {
      margin: 0 0 6px;
      font-size: 21px;
      font-weight: 650;
    }
  }

  .configuration-card p {
    margin: 0;
    font-size: 13px;
    line-height: 1.6;
    color: var(--el-text-color-regular);
  }

  .configuration-fields {
    min-width: 0;
    padding: 0;
    margin: 0;
    isolation: isolate;
    border: 0;
  }

  .configuration-field,
  .configuration-footer {
    border-top: 1px solid var(--el-border-color-lighter);
  }

  .configuration-field__heading {
    align-items: flex-start;
    justify-content: space-between;
    margin-bottom: 12px;

    h3 {
      margin: 0 0 4px;
      font-size: 15px;
      font-weight: 650;
    }
  }

  .configuration-source,
  .configuration-number span,
  .configuration-toggle span,
  .configuration-status span {
    font-size: 13px;
    color: var(--el-text-color-regular);
  }

  .configuration-source {
    flex-shrink: 0;
  }

  .configuration-number input {
    width: 100px;
    min-width: 0;
    min-height: 38px;
    padding: 7px 10px;
    font: inherit;
    color: var(--el-text-color-primary);
    background: var(--default-box-color);
    border: 1px solid var(--el-border-color);
    border-radius: 6px;

    &:focus-visible {
      outline: 2px solid var(--el-color-primary);
      outline-offset: 1px;
    }
  }

  .configuration-footer {
    position: sticky;
    bottom: 0;
    z-index: 1;
    flex-wrap: wrap;
    justify-content: space-between;
    min-height: 76px;
    background: var(--default-box-color);
    border-radius: 0 0 12px 12px;
  }

  .configuration-status {
    display: grid;
    gap: 3px;
    font-size: 13px;
  }

  .configuration-actions .el-button + .el-button {
    margin-left: 0;
  }

  .configuration-state {
    padding: 18px 26px;
  }

  .configuration-error {
    flex-basis: 100%;
    padding: 8px 12px;
    font-size: 13px;
    color: var(--el-color-danger);
    background: var(--el-color-danger-light-9);
    border-radius: 6px;
  }

  @media (width <= 1100px) {
    .configuration-layout {
      grid-template-columns: minmax(0, 1fr);
      gap: 12px;
    }

    .configuration-nav {
      grid-template-columns: repeat(auto-fit, minmax(115px, 1fr));
    }
  }

  @media (width <= 680px) {
    .configuration-card__heading,
    .configuration-field,
    .configuration-footer {
      padding: 16px;
    }
  }
</style>
