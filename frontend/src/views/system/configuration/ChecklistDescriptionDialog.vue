<template>
  <ElDialog
    v-model="open"
    class="checklist-description-dialog"
    append-to-body
    width="min(560px, calc(100% - 28px))"
    @opened="focusEditor"
    :title="editing ? (description.trim() ? '修改检查项简介' : '新增检查项简介') : '检查项简介'"
  >
    <template #header="{ titleId }">
      <div class="checklist-description-dialog__heading">
        <span class="checklist-description-dialog__icon" aria-hidden="true">
          <ArtSvgIcon icon="ri:file-text-line" />
        </span>
        <div>
          <h2 :id="titleId">{{ name }}<span class="sr-only">检查项简介</span></h2>
          <p v-if="path">{{ path }}</p>
        </div>
      </div>
    </template>
    <ElInput
      v-if="editing"
      v-model="draft"
      ref="editor"
      class="checklist-description-dialog__editor"
      type="textarea"
      :rows="7"
      :maxlength="8000"
      show-word-limit
      aria-label="检查项简介"
      placeholder="填写识别所需的语义、业务口径或文档线索"
    />
    <div v-else class="checklist-description-dialog__content" tabindex="0">{{ description }}</div>
    <template #footer>
      <div class="checklist-description-dialog__actions">
        <ElButton v-if="hasDescription" type="danger" plain @click="apply('')">删除简介</ElButton>
        <div>
          <ElButton @click="cancel">{{ editing ? '取消' : '关闭' }}</ElButton>
          <ElButton v-if="editing" type="primary" :disabled="!draft.trim()" @click="apply(draft)">
            应用到草稿
          </ElButton>
          <ElButton v-else type="primary" @click="startEditing">修改</ElButton>
        </div>
      </div>
    </template>
  </ElDialog>
</template>

<script setup lang="ts">
  const open = defineModel<boolean>('open', { required: true })
  const props = defineProps<{ name: string; path: string; description: string }>()
  const emit = defineEmits<{ apply: [description: string] }>()
  const editor = ref<{ focus: () => void }>()
  const draft = ref('')
  const editing = ref(false)
  const hasDescription = computed(() => Boolean(props.description.trim()))

  watch(open, (visible) => {
    if (!visible) return
    draft.value = props.description
    editing.value = !hasDescription.value
  })

  function focusEditor() {
    if (editing.value) editor.value?.focus()
  }

  async function startEditing() {
    editing.value = true
    await nextTick()
    focusEditor()
  }

  function apply(description: string) {
    emit('apply', description.trim())
    open.value = false
  }

  function cancel() {
    if (editing.value && hasDescription.value) {
      draft.value = props.description
      editing.value = false
    } else {
      open.value = false
    }
  }
</script>

<style scoped lang="scss">
  :global(.checklist-description-dialog.el-dialog) {
    --el-dialog-padding-primary: 20px;
    --el-dialog-border-radius: 14px;
  }

  :global(.checklist-description-dialog > .el-dialog__header) {
    padding-bottom: 12px;
  }

  :global(.checklist-description-dialog > .el-dialog__body) {
    padding: 0 !important;
    margin: 0;
  }

  :global(.checklist-description-dialog > .el-dialog__footer) {
    padding-top: 14px;
  }

  .checklist-description-dialog__heading {
    display: flex;
    gap: 10px;
    align-items: center;
    padding-right: 18px;
    overflow-wrap: anywhere;

    h2 {
      margin: 0;
      font-size: 17px;
      font-weight: 650;
      color: var(--el-text-color-primary);
    }

    p {
      margin: 3px 0 0;
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  .checklist-description-dialog__icon {
    display: grid;
    flex-shrink: 0;
    place-items: center;
    width: 34px;
    height: 34px;
    font-size: 18px;
    color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
    border-radius: 8px;
  }

  .checklist-description-dialog__editor :deep(textarea) {
    max-height: 45dvh;
  }

  .checklist-description-dialog__content {
    max-height: min(50dvh, 360px);
    padding: 10px 12px;
    overflow: auto;
    line-height: 1.65;
    overflow-wrap: anywhere;
    white-space: pre-wrap;
    background: var(--el-fill-color-light);
    border: 1px solid var(--el-border-color-lighter);
    border-radius: 8px;
  }

  .checklist-description-dialog__actions {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    justify-content: space-between;

    :deep(.el-button) {
      min-height: 34px;
      border-radius: 7px;
    }

    > div {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-inline-start: auto;
    }

    :deep(.el-button + .el-button) {
      margin-left: 0;
    }
  }
</style>
