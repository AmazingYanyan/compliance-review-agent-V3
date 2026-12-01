<template>
  <main class="configuration-page">
    <header class="configuration-header">
      <div class="configuration-heading">
        <span class="configuration-heading__icon" aria-hidden="true">
          <ArtSvgIcon icon="ri:settings-4-line" />
        </span>
        <div>
          <h1>系统配置</h1>
          <p>管理所有账号共用的业务规则。</p>
        </div>
      </div>
      <ElButton class="preferences-button" @click="mittBus.emit('openSetting')">
        <ArtSvgIcon icon="ri:palette-line" aria-hidden="true" /> 工作区偏好
      </ElButton>
    </header>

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
                <h3 :id="'setting-label-' + field.key">{{ field.label }}</h3>
                <p :id="'setting-help-' + field.key">{{ field.description }}</p>
              </div>
              <ElButton
                v-if="(field.overridden || field.key in changes) && changes[field.key] !== null"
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

            <div v-else class="configuration-options">
              <div
                v-for="(option, index) in optionValues(field)"
                :key="index"
                class="configuration-option"
              >
                <input
                  type="text"
                  :value="option"
                  :maxlength="field.maximum"
                  :aria-label="field.label + '选项 ' + (index + 1)"
                  required
                  @input="editOption(field, index, $event)"
                />
                <ElButton
                  text
                  native-type="button"
                  :disabled="optionValues(field).length <= 1 || saving || loading"
                  :aria-label="'移除' + field.label + '选项 ' + (index + 1)"
                  @click="removeOption(field, index)"
                  >移除</ElButton
                >
              </div>
              <ElButton
                text
                type="primary"
                native-type="button"
                :disabled="optionValues(field).length >= field.maxOptions || saving || loading"
                :aria-label="'添加' + field.label + '选项'"
                @click="addOption(field)"
              >
                <ArtSvgIcon icon="ri:add-line" aria-hidden="true" /> 添加选项
              </ElButton>
            </div>
          </section>
        </fieldset>

        <footer class="configuration-footer">
          <div v-if="saveError" class="configuration-error" role="alert">
            {{ saveError }}
            <ElButton v-if="conflict" text native-type="button" :loading="loading" @click="load">
              放弃草稿并重新加载
            </ElButton>
          </div>
          <div class="configuration-status" role="status">
            <strong v-if="dirtyCount">{{ dirtyCount }} 项未保存</strong>
            <strong v-else-if="saved">配置已保存</strong>
            <span v-if="configuration.updatedAt">
              {{ formatTimestamp(configuration.updatedAt) }} · {{ configuration.updatedBy }}
            </span>
            <span v-else>当前使用默认配置</span>
          </div>
          <div class="configuration-actions">
            <ElButton
              :disabled="!dirtyCount || saving || loading"
              native-type="button"
              @click="discard"
            >
              放弃修改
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
  </main>
</template>

<script setup lang="ts">
  import { onBeforeRouteLeave } from 'vue-router'
  import {
    getSystemConfiguration,
    saveSystemConfiguration,
    type ConfigurationSection,
    type SettingField,
    type SettingValue,
    type SystemConfiguration
  } from '@/api/system-configuration'
  import { HttpError } from '@/utils/http/error'
  import { mittBus } from '@/utils/sys'

  defineOptions({ name: 'SystemConfiguration' })

  const configuration = shallowRef<SystemConfiguration>()
  const values = reactive<Record<string, SettingValue | undefined>>({})
  const changes = reactive<Record<string, SettingValue | null>>({})
  const activeKey = ref('')
  const loading = ref(false)
  const saving = ref(false)
  const saved = ref(false)
  const loadError = ref('')
  const saveError = ref('')
  const conflict = ref(false)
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

  function discard() {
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
    saved.value = false
    if (!conflict.value) saveError.value = ''
    if (JSON.stringify(value) === JSON.stringify(field.value)) delete changes[field.key]
    else changes[field.key] = value ?? Number.NaN
  }

  function reset(field: SettingField) {
    update(field, field.defaultValue)
    if (field.overridden) changes[field.key] = null
  }

  function sectionIsDirty(section: ConfigurationSection) {
    return section.fields.some((field) => field.key in changes)
  }

  function updateNumber(field: SettingField, event: Event) {
    const input = event.target as HTMLInputElement
    update(field, input.value ? input.valueAsNumber : undefined)
  }

  function optionValues(field: Extract<SettingField, { kind: 'options' }>) {
    return values[field.key] as string[]
  }

  function editOption(
    field: Extract<SettingField, { kind: 'options' }>,
    index: number,
    event: Event
  ) {
    const options = [...optionValues(field)]
    options[index] = (event.target as HTMLInputElement).value
    update(field, options)
  }

  function removeOption(field: Extract<SettingField, { kind: 'options' }>, index: number) {
    update(
      field,
      optionValues(field).filter((_, position) => position !== index)
    )
  }

  function addOption(field: Extract<SettingField, { kind: 'options' }>) {
    update(field, [...optionValues(field), ''])
    nextTick(() => {
      const count = optionValues(field).length
      document
        .querySelector<HTMLInputElement>(`[aria-label="${field.label}选项 ${count}"]`)
        ?.focus()
    })
  }

  function validateChanges() {
    for (const section of configuration.value?.sections ?? []) {
      for (const field of section.fields) {
        const value = changes[field.key]
        if (value === null || value === undefined) continue
        const invalid =
          (field.kind === 'number' &&
            (typeof value !== 'number' ||
              !Number.isInteger(value) ||
              value < field.minimum ||
              value > field.maximum)) ||
          (Array.isArray(value) &&
            (value.some((option) => !option.trim()) ||
              new Set(value.map((option) => option.trim().toLowerCase())).size !== value.length))
        if (invalid) {
          activeKey.value = section.key
          saveError.value =
            field.kind === 'number'
              ? `「${field.label}」须填写 ${field.minimum} 到 ${field.maximum} 之间的整数。`
              : `「${field.label}」的选项须填写且不能重复。`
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
      const data = await saveSystemConfiguration(configuration.value.revision, { ...changes })
      apply(data)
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
    window.addEventListener('beforeunload', confirmUnload)
    void load()
  })
  onUnmounted(() => {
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

  .configuration-header,
  .configuration-heading,
  .configuration-field__heading,
  .configuration-option,
  .configuration-number,
  .configuration-toggle,
  .configuration-footer,
  .configuration-actions {
    display: flex;
    gap: 12px;
    align-items: center;
  }

  .configuration-header {
    justify-content: space-between;
    padding: 28px 30px;
    margin-bottom: 22px;
    color: #f1f8fc;
    background: linear-gradient(108deg, #10283e, #194654);
    border-radius: 14px;

    h1 {
      margin: 0 0 6px;
      font-size: clamp(24px, 3vw, 32px);
      font-weight: 700;
    }

    p {
      margin: 0;
      font-size: 14px;
      color: #c9dae5;
    }
  }

  .configuration-heading {
    gap: 16px;
  }

  .configuration-heading__icon {
    display: grid;
    flex-shrink: 0;
    place-items: center;
    width: 46px;
    height: 46px;
    font-size: 25px;
    color: #b8f0e4;
    background: rgb(185 240 229 / 13%);
    border-radius: 12px;
  }

  .preferences-button .art-svg-icon,
  .configuration-options .art-svg-icon {
    margin-right: 5px;
    font-size: 16px;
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

  .configuration-number input,
  .configuration-option input {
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

  .configuration-number input {
    width: 100px;
  }

  .configuration-options {
    display: grid;
    gap: 7px;
    justify-items: start;
    max-width: 410px;
  }

  .configuration-option {
    width: 100%;

    input {
      flex: 1;
      scroll-margin-bottom: 125px;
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

  @media (width <= 680px) {
    .configuration-layout {
      grid-template-columns: minmax(0, 1fr);
      gap: 12px;
    }

    .configuration-nav {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .configuration-header {
      flex-wrap: wrap;
      padding: 18px;
    }

    .configuration-card__heading,
    .configuration-field,
    .configuration-footer {
      padding: 16px;
    }
  }
</style>
