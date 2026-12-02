<template>
  <div class="checklist-level">
    <div class="checklist-level__heading">
      <strong
        >{{ label }}
        <span v-if="nodes.length" class="checklist-count">{{ nodes.length }}</span></strong
      >
      <ChecklistAction
        icon="ri:add-line"
        :label="'添加' + label"
        :hint="'添加' + label"
        :disabled="disabled || nodes.length >= maxSiblings"
        @click="add"
      />
    </div>
    <p v-if="!nodes.length" class="checklist-empty">暂无{{ label }}</p>
    <ul v-else class="checklist-list">
      <li
        v-for="(node, index) in nodes"
        :key="nodeKey(node)"
        :data-checklist-node="nodeKey(node)"
        class="checklist-node"
      >
        <div
          class="checklist-row"
          :class="{ 'is-expanded': 'children' in node && isOpen(node, index) }"
        >
          <input
            v-if="editingKey === nodeKey(node)"
            :ref="(element) => setInput(nodeKey(node), element)"
            :value="node.name"
            :maxlength="maxLength"
            :aria-label="label + '名称：' + contextName(node)"
            :data-checklist-input="[...path, index].join('-')"
            :aria-invalid="isInvalid(index) || undefined"
            :aria-describedby="isInvalid(index) ? 'configuration-save-error' : undefined"
            :placeholder="'输入' + label + '名称'"
            @input="edit(index, { ...node, name: inputValue($event) })"
            @blur="finishName(node)"
            @keydown="handleNameKey($event, index, node)"
          />
          <button
            v-else-if="'children' in node"
            type="button"
            class="checklist-branch"
            :aria-label="contextName(node)"
            :aria-expanded="isOpen(node, index)"
            @click="toggle(node, index)"
          >
            <ArtSvgIcon
              :icon="isOpen(node, index) ? 'ri:arrow-down-s-line' : 'ri:arrow-right-s-line'"
              aria-hidden="true"
            />
            <span>{{ node.name.trim() || '未命名' + label }}</span>
          </button>
          <span v-else class="checklist-leaf">{{ node.name.trim() || '未命名' + label }}</span>
          <div class="checklist-row__actions">
            <ChecklistAction
              icon="ri:pencil-line"
              :label="'修改' + label + ' ' + contextName(node)"
              :hint="'修改' + label"
              :disabled="disabled || editingKey === nodeKey(node)"
              data-checklist-edit
              @click="startEditing(node)"
            />
            <template v-if="!('children' in node)">
              <ChecklistAction
                icon="ri:file-text-line"
                :label="'检查项简介 ' + contextName(node)"
                :hint="node.description.trim() ? '查看简介' : '添加简介'"
                :marked="Boolean(node.description.trim())"
                :disabled="disabled"
                @click="emit('describe', { parentKeys, node, ancestors })"
              />
              <ChecklistAction
                icon="ri:arrow-up-line"
                :disabled="disabled || index === 0"
                :label="'上移 ' + contextName(node)"
                hint="上移"
                @click="move(index, -1)"
              />
              <ChecklistAction
                icon="ri:arrow-down-line"
                :disabled="disabled || index === nodes.length - 1"
                :label="'下移 ' + contextName(node)"
                hint="下移"
                @click="move(index, 1)"
              />
            </template>
            <ChecklistAction
              icon="ri:delete-bin-6-line"
              danger
              :disabled="disabled"
              :label="'移除' + label + ' ' + contextName(node)"
              :hint="'移除' + label"
              @click="remove(node)"
            />
          </div>
        </div>
        <ChecklistDisclosure v-if="'children' in node" :open="isOpen(node, index)">
          <div class="checklist-contents">
            <ChecklistLevel
              :nodes="node.children"
              :depth="depth + 1"
              :max-siblings="maxSiblings"
              :disabled="disabled"
              :ancestors="[...ancestors, node.name.trim() || '未命名' + label]"
              :path="[...path, index]"
              :parent-keys="[...parentKeys, nodeKey(node)]"
              :invalid-path="invalidPath"
              :expand-all="expandAll"
              @update:nodes="edit(index, { ...node, children: $event })"
              @remove="emit('remove', $event)"
              @describe="emit('describe', $event)"
            />
          </div>
        </ChecklistDisclosure>
      </li>
    </ul>
  </div>
</template>

<script setup lang="ts">
  import type { ComponentPublicInstance } from 'vue'
  import type { ChecklistNode } from '@/api/system-configuration'
  import ChecklistAction from './ChecklistAction.vue'
  import ChecklistDisclosure from './ChecklistDisclosure.vue'
  import { checklistExpansionKey, nodeKey, replaceNode } from './checklist-editor'

  const props = defineProps<{
    nodes: ChecklistNode[]
    depth: number
    maxSiblings: number
    disabled: boolean
    ancestors: string[]
    path: number[]
    parentKeys: number[]
    invalidPath?: number[]
    expandAll: boolean
  }>()
  const emit = defineEmits<{
    'update:nodes': [nodes: ChecklistNode[]]
    remove: [target: { parentKeys: number[]; node: ChecklistNode; ancestors: string[] }]
    describe: [target: { parentKeys: number[]; node: ChecklistNode; ancestors: string[] }]
  }>()

  const levels = ['业务类型', '材料主体', '材料类型', '检查项']
  const limits = [30, 20, 60, 60]
  const label = computed(() => levels[props.depth])
  const maxLength = computed(() => limits[props.depth])
  const { expanded, collapsed } = inject(checklistExpansionKey)!
  const inputs = new Map<number, HTMLInputElement>()
  const editingKey = ref<number>()
  let originalName = ''

  watch(
    () => props.invalidPath,
    (target) => {
      if (!target || !props.path.every((part, depth) => part === target[depth])) return
      const node = props.nodes[target[props.path.length]]
      if (!node) return
      if (target.length === props.path.length + 1) {
        void startEditing(node)
      } else if ('children' in node) {
        const key = nodeKey(node)
        expanded.add(key)
        collapsed.delete(key)
      }
    },
    { immediate: true }
  )

  function contextName(node: ChecklistNode) {
    const name = node.name.trim() || '未命名' + label.value
    return props.ancestors.length ? `${name}（${props.ancestors.join(' / ')}）` : name
  }

  function isInvalid(index: number) {
    return (
      props.invalidPath?.length === props.path.length + 1 &&
      props.path.every((part, depth) => part === props.invalidPath?.[depth]) &&
      props.invalidPath[props.path.length] === index
    )
  }

  function isOpen(node: ChecklistNode, index: number) {
    if (
      props.invalidPath &&
      props.path.every((part, depth) => part === props.invalidPath?.[depth]) &&
      props.invalidPath[props.path.length] === index
    )
      return true
    const key = nodeKey(node)
    return props.expandAll ? !collapsed.has(key) : expanded.has(key)
  }

  function toggle(node: ChecklistNode, index: number) {
    const key = nodeKey(node)
    const open = isOpen(node, index)
    if (props.expandAll) {
      if (open) collapsed.add(key)
      else collapsed.delete(key)
    } else if (open) expanded.delete(key)
    else expanded.add(key)
  }

  async function startEditing(node: ChecklistNode) {
    const key = nodeKey(node)
    if (editingKey.value !== key) {
      originalName = node.name
      editingKey.value = key
    }
    await nextTick()
    inputs.get(key)?.focus()
  }

  function finishName(node: ChecklistNode, returnFocus = false) {
    const key = nodeKey(node)
    if (editingKey.value !== key) return
    editingKey.value = undefined
    if (returnFocus) void focusEditButton(key)
  }

  function handleNameKey(event: KeyboardEvent, index: number, node: ChecklistNode) {
    if (event.isComposing || !['Enter', 'Escape'].includes(event.key)) return
    event.preventDefault()
    if (event.key === 'Escape') edit(index, { ...node, name: originalName })
    finishName(node, true)
  }

  async function focusEditButton(key: number) {
    await nextTick()
    document
      .querySelector<HTMLButtonElement>(`[data-checklist-node="${key}"] [data-checklist-edit]`)
      ?.focus()
  }

  function setInput(key: number, element: Element | ComponentPublicInstance | null) {
    if (element instanceof HTMLInputElement) inputs.set(key, element)
    else inputs.delete(key)
  }

  function inputValue(event: Event) {
    return (event.target as HTMLInputElement | HTMLTextAreaElement).value
  }

  function edit(index: number, node: ChecklistNode) {
    emit(
      'update:nodes',
      props.nodes.map((entry, position) => (position === index ? replaceNode(entry, node) : entry))
    )
  }

  async function add() {
    const node = props.depth === 3 ? { name: '', description: '' } : { name: '', children: [] }
    const key = nodeKey(node)
    expanded.add(key)
    emit('update:nodes', [...props.nodes, node])
    await startEditing(node)
  }

  function move(index: number, offset: number) {
    const updated = [...props.nodes]
    const [node] = updated.splice(index, 1)
    updated.splice(index + offset, 0, node)
    emit('update:nodes', updated)
    void focusEditButton(nodeKey(node))
  }

  function remove(node: ChecklistNode) {
    emit('remove', { parentKeys: props.parentKeys, node, ancestors: props.ancestors })
  }
</script>

<style scoped lang="scss">
  .checklist-level {
    min-width: 0;
  }

  .checklist-level__heading,
  .checklist-branch,
  .checklist-row,
  .checklist-row__actions {
    display: flex;
    gap: 6px;
    align-items: center;
  }

  .checklist-level__heading {
    justify-content: space-between;
    margin-bottom: 3px;
    font-size: 13px;
  }

  .checklist-count {
    margin-inline-start: 4px;
    font-size: 12px;
    font-weight: 400;
    color: var(--el-text-color-secondary);
  }

  .checklist-empty {
    padding: 8px 0;
    margin: 0;
    font-size: 13px;
    color: var(--el-text-color-regular);
  }

  .checklist-list {
    display: grid;
    gap: 5px;
    padding: 0;
    margin: 0;
    list-style: none;
  }

  .checklist-row {
    min-height: 38px;
    padding: 2px 4px;
    font-size: 14px;
    background: var(--el-fill-color-light);
    border: 1px solid transparent;
    border-radius: 7px;

    &.is-expanded {
      background: var(--el-color-primary-light-9);
      border-color: var(--el-color-primary-light-8);
    }
  }

  @media (hover: hover) and (pointer: fine) {
    .checklist-row {
      position: relative;
      transition:
        transform 140ms ease-out,
        border-color 140ms ease-out;

      &:hover {
        z-index: 1;
        border-color: var(--el-color-primary-light-7);
        transform: scale(1.006, 1.025);
      }
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .checklist-row {
      transition: none;

      &:hover {
        transform: none;
      }
    }
  }

  .checklist-branch,
  .checklist-leaf {
    flex: 1;
    min-width: 0;
    padding: 5px 4px;
    color: var(--el-text-color-primary);
    text-align: left;
    overflow-wrap: anywhere;
  }

  .checklist-branch {
    align-self: stretch;
    cursor: pointer;
    background: transparent;
    border-radius: 4px;

    &:hover {
      color: var(--el-color-primary);
    }

    :deep(.art-svg-icon) {
      flex-shrink: 0;
    }
  }

  .checklist-row__actions {
    gap: 1px;
    margin-inline-start: auto;
  }

  .checklist-contents {
    display: grid;
    gap: 8px;
    padding: 5px 0 4px 10px;
    margin-left: 9px;
    border-left: 1px solid var(--el-border-color);
  }

  .checklist-row input {
    flex: 1;
    min-width: 0;
    min-height: 30px;
    padding: 4px 6px;
    font: inherit;
    font-size: 14px;
    color: var(--el-text-color-primary);
    background: var(--default-box-color);
    border: 1px solid var(--el-border-color);
    border-radius: 5px;
    scroll-margin-bottom: 130px;

    &[aria-invalid='true'] {
      border-color: var(--el-color-danger);
    }
  }

  .checklist-row input:focus-visible,
  .checklist-branch:focus-visible {
    outline: 2px solid var(--el-color-primary);
    outline-offset: 1px;
  }

  @media (width <= 420px) {
    .checklist-contents {
      padding-left: 4px;
      margin-left: 3px;
    }
  }
</style>
