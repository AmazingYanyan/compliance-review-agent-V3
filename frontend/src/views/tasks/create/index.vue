<template>
  <div class="task-create-page">
    <RouterLink class="task-create-back" :to="{ name: 'TaskList' }">
      <ElIcon aria-hidden="true"><ArrowLeft /></ElIcon>
      返回我的任务
    </RouterLink>

    <header class="task-create-heading">
      <h1>新建任务</h1>
      <p>选择材料主体和业务类型，再添加这次审查的材料。</p>
    </header>

    <ElForm
      ref="formRef"
      class="task-create-form"
      :model="form"
      :rules="rules"
      label-position="top"
      require-asterisk-position="right"
      @submit.prevent="submit"
    >
      <section class="task-create-card" aria-labelledby="task-details-title">
        <div class="task-create-card__heading">
          <span class="task-create-card__icon"
            ><ElIcon aria-hidden="true"><Tickets /></ElIcon
          ></span>
          <h2 id="task-details-title">任务信息</h2>
        </div>
        <div class="task-create-fields">
          <ElFormItem label="材料主体" prop="subject">
            <ElSelect
              v-model="form.subject"
              placeholder="请选择材料主体"
              @change="confirmed = false"
            >
              <ElOption
                v-for="option in subjectOptions"
                :key="option"
                :label="option"
                :value="option"
              />
            </ElSelect>
          </ElFormItem>
          <ElFormItem label="业务类型" prop="business">
            <ElSelect
              v-model="form.business"
              placeholder="请选择业务类型"
              @change="confirmed = false"
            >
              <ElOption
                v-for="option in businessOptions"
                :key="option"
                :label="option"
                :value="option"
              />
            </ElSelect>
          </ElFormItem>
        </div>
      </section>

      <section class="task-create-card" aria-labelledby="task-files-title">
        <div class="task-create-card__heading">
          <span class="task-create-card__icon"
            ><ElIcon aria-hidden="true"><Files /></ElIcon
          ></span>
          <h2 id="task-files-title">审查材料</h2>
        </div>
        <div
          class="task-files-drop"
          :class="{ 'task-files-drop--active': dragging }"
          @dragover.prevent="dragging = true"
          @dragleave="leaveDropArea"
          @drop.prevent="dropFiles"
        >
          <ElIcon class="task-files-drop__icon" aria-hidden="true"><UploadFilled /></ElIcon>
          <p>拖拽文件到此处</p>
          <p id="task-file-format">支持同时选择多份 PNG、PDF 文件</p>
          <button
            ref="chooseButton"
            type="button"
            class="task-create-button task-create-button--secondary"
            aria-describedby="task-file-format"
            @click="fileInput?.click()"
          >
            选择文件
          </button>
          <input
            ref="fileInput"
            type="file"
            accept=".png,.pdf,image/png,application/pdf"
            multiple
            hidden
            @change="selectFiles"
          />
        </div>
        <p v-if="fileError" class="task-create-error" role="alert">{{ fileError }}</p>
        <ul v-if="files.length" class="task-file-list" aria-label="已选材料">
          <li v-for="item in files" :key="item.id">
            <ElIcon aria-hidden="true"><Document /></ElIcon>
            <span class="task-file-list__name">{{ item.file.name }}</span>
            <button
              type="button"
              :aria-label="'移除 ' + item.file.name"
              @click="removeFile(item.id)"
            >
              移除
            </button>
          </li>
        </ul>
      </section>

      <footer class="task-create-footer">
        <p role="status">
          {{
            confirmed
              ? `已校验 ${files.length} 份材料，文件保留在当前页面。`
              : '文件暂存于当前页面。'
          }}
        </p>
        <button type="submit" class="task-create-button task-create-button--primary">
          开始 <ElIcon aria-hidden="true"><ArrowRight /></ElIcon>
        </button>
      </footer>
    </ElForm>
  </div>
</template>

<script setup lang="ts">
  import {
    ArrowLeft,
    ArrowRight,
    Document,
    Files,
    Tickets,
    UploadFilled
  } from '@element-plus/icons-vue'
  import type { FormInstance, FormRules } from 'element-plus'

  defineOptions({ name: 'TaskCreate' })

  const subjectOptions = ['借款人', '担保人', '质押人']
  const businessOptions = ['一般授信-简单', '一般授信-复杂', '一般授信-完整']
  const form = reactive({ subject: '', business: '' })
  const rules: FormRules<typeof form> = {
    subject: [{ required: true, message: '请选择材料主体', trigger: 'change' }],
    business: [{ required: true, message: '请选择业务类型', trigger: 'change' }]
  }

  const formRef = ref<FormInstance>()
  const fileInput = ref<HTMLInputElement>()
  const chooseButton = ref<HTMLButtonElement>()
  const files = shallowRef<{ id: number; file: File }[]>([])
  const fileError = ref('')
  const dragging = ref(false)
  const confirmed = ref(false)
  let nextFileId = 0

  function addFiles(incoming: FileList) {
    confirmed.value = false
    const accepted: typeof files.value = []
    const rejected: string[] = []
    for (const file of Array.from(incoming)) {
      if (file.size > 0 && /\.(png|pdf)$/i.test(file.name)) {
        accepted.push({ id: nextFileId++, file })
      } else {
        rejected.push(file.name)
      }
    }
    files.value = [...files.value, ...accepted]
    fileError.value = rejected.length
      ? `请选择非空的 PNG 或 PDF 文件。未添加 ${rejected.join('、')}。`
      : ''
  }

  function selectFiles(event: Event) {
    const input = event.target as HTMLInputElement
    if (input.files?.length) addFiles(input.files)
    input.value = ''
  }

  function leaveDropArea(event: DragEvent) {
    const area = event.currentTarget as HTMLElement
    if (!(event.relatedTarget instanceof Node) || !area.contains(event.relatedTarget)) {
      dragging.value = false
    }
  }

  function dropFiles(event: DragEvent) {
    dragging.value = false
    if (event.dataTransfer?.files.length) addFiles(event.dataTransfer.files)
  }

  function removeFile(id: number) {
    files.value = files.value.filter((item) => item.id !== id)
    fileError.value = ''
    confirmed.value = false
  }

  async function submit() {
    const valid = await formRef.value?.validate().catch(() => false)
    if (!files.value.length) {
      if (!fileError.value) fileError.value = '请至少选择一份审查材料。'
      if (valid) chooseButton.value?.focus()
      return
    }
    if (valid) confirmed.value = true
  }
</script>

<style lang="scss" scoped>
  .task-create-page {
    width: 100%;
    max-width: 980px;
    padding: 16px 0 32px;
    margin: 0 auto;
    color: var(--review-ink);
  }

  .task-create-back {
    display: inline-flex;
    gap: 6px;
    align-items: center;
    padding-block: 5px;
    font-size: 13px;
    font-weight: 600;
    color: var(--review-accent);
  }

  .task-create-heading {
    margin: 12px 0 20px;

    h1 {
      margin: 0;
      font-size: clamp(25px, 3vw, 32px);
      font-weight: 700;
    }

    p {
      margin: 6px 0 0;
      font-size: 14px;
      color: var(--review-muted);
    }
  }

  .task-create-form {
    display: grid;
    gap: 14px;
  }

  .task-create-card {
    min-width: 0;
    padding: 21px 24px;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 14px;
  }

  .task-create-card__heading {
    display: flex;
    gap: 10px;
    align-items: center;
    margin: 0 0 14px;

    h2 {
      margin: 0;
      font-size: 16px;
      font-weight: 700;
    }
  }

  .task-create-card__icon {
    display: grid;
    place-items: center;
    width: 30px;
    height: 30px;
    font-size: 16px;
    color: var(--review-accent);
    background: var(--review-soft);
    border-radius: 8px;
  }

  .task-create-fields {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px 20px;

    :deep(.el-form-item) {
      margin-bottom: 9px;
    }

    :deep(.el-select) {
      width: 100%;
    }
  }

  .task-files-drop {
    display: grid;
    gap: 7px;
    justify-items: center;
    padding: 21px 12px;
    text-align: center;
    background: var(--review-canvas);
    border: 1px dashed var(--review-active-ink);
    border-radius: 10px;

    p {
      margin: 0;
      font-size: 14px;
      font-weight: 600;
    }

    #task-file-format {
      font-size: 12px;
      font-weight: 400;
      color: var(--review-muted);
    }
  }

  .task-files-drop--active {
    background: var(--review-soft);
    border-color: var(--review-accent);
  }

  .task-files-drop__icon {
    font-size: 26px;
    color: var(--review-accent);
  }

  .task-create-button {
    display: inline-flex;
    gap: 8px;
    align-items: center;
    justify-content: center;
    min-height: 36px;
    padding: 0 15px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    border: 1px solid transparent;
    border-radius: 8px;

    &:focus-visible {
      outline: 2px solid var(--review-accent);
      outline-offset: 2px;
    }
  }

  .task-create-button--secondary {
    margin-top: 3px;
    color: var(--review-accent);
    background: var(--review-surface);
    border-color: var(--review-line);

    &:hover {
      background: var(--review-soft);
    }
  }

  .task-create-button--primary {
    min-width: 88px;
    color: #fff;
    background: #0c6b60;

    &:hover {
      background: #115b54;
    }
  }

  .task-create-error {
    margin: 8px 0 0;
    font-size: 13px;
    color: var(--el-color-danger);
    overflow-wrap: anywhere;
  }

  .task-file-list {
    padding: 0;
    margin: 10px 0 0;
    list-style: none;

    li {
      display: flex;
      gap: 8px;
      align-items: center;
      min-height: 41px;
      border-bottom: 1px solid var(--review-line);
    }

    li > .el-icon {
      flex: none;
      color: var(--review-accent);
    }

    button {
      flex: none;
      padding: 6px;
      font-size: 13px;
      color: var(--review-accent);
      cursor: pointer;
      background: transparent;

      &:hover {
        text-decoration: underline;
      }
    }
  }

  .task-file-list__name {
    flex: 1;
    min-width: 0;
    padding-block: 5px;
    font-size: 13px;
    overflow-wrap: anywhere;
  }

  .task-create-footer {
    display: flex;
    gap: 10px;
    align-items: center;
    justify-content: space-between;

    p {
      margin: 0;
      font-size: 13px;
      color: var(--review-muted);
    }
  }

  @media (width <= 600px) {
    .task-create-card {
      padding: 16px;
    }

    .task-create-fields {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
