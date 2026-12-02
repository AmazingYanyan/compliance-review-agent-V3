<template>
  <button
    type="button"
    class="checklist-action"
    :class="{ 'is-danger': danger, 'has-content': marked }"
    :aria-label="label"
    :aria-expanded="expanded"
    :disabled="disabled"
  >
    <ArtSvgIcon :icon="icon" aria-hidden="true" />
    <span class="checklist-action__hint" aria-hidden="true">{{ hint }}</span>
  </button>
</template>

<script setup lang="ts">
  defineProps<{
    icon: string
    label: string
    hint: string
    danger?: boolean
    marked?: boolean
    disabled?: boolean
    expanded?: boolean
  }>()
</script>

<style scoped lang="scss">
  .checklist-action {
    position: relative;
    display: grid;
    flex-shrink: 0;
    place-items: center;
    width: 30px;
    height: 30px;
    padding: 0;
    font-size: 16px;
    color: var(--el-text-color-secondary);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: 5px;

    &:enabled:is(:hover, :focus-visible, [aria-expanded='true']) {
      z-index: 2;
      color: var(--el-color-primary);
      background: var(--el-color-primary-light-8);
    }

    &:enabled.is-danger:is(:hover, :focus-visible) {
      color: var(--el-color-danger);
      background: var(--el-color-danger-light-9);
    }

    &.has-content {
      color: var(--el-color-primary);
    }

    &:focus-visible {
      outline: 2px solid var(--el-color-primary);
      outline-offset: 1px;
    }

    &:disabled {
      cursor: default;
      opacity: 0.35;
    }
  }

  .checklist-action__hint {
    position: absolute;
    inset-inline-end: 0;
    bottom: calc(100% + 5px);
    z-index: 1;
    padding: 4px 7px;
    font-size: 12px;
    line-height: 1.4;
    color: var(--el-bg-color, #fff);
    white-space: nowrap;
    pointer-events: none;
    background: var(--el-text-color-primary, #172b40);
    border-radius: 4px;
    opacity: 0;
    transition: opacity 160ms ease;
  }

  .checklist-action:enabled:is(:hover, :focus-visible) .checklist-action__hint {
    opacity: 1;
    transition-delay: 500ms;
  }

  @media (prefers-reduced-motion: reduce) {
    .checklist-action__hint {
      transition-duration: 0s;
    }
  }
</style>
