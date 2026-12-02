<template>
  <Transition name="checklist-disclosure">
    <div v-if="open" class="checklist-disclosure">
      <div class="checklist-disclosure__inner"><slot /></div>
    </div>
  </Transition>
</template>

<script setup lang="ts">
  defineProps<{ open: boolean }>()
</script>

<style scoped lang="scss">
  .checklist-disclosure {
    display: grid;
    grid-template-rows: 1fr;
  }

  .checklist-disclosure__inner {
    min-height: 0;
  }

  .checklist-disclosure-enter-active,
  .checklist-disclosure-leave-active {
    transition:
      grid-template-rows 180ms ease,
      opacity 150ms ease;

    > .checklist-disclosure__inner {
      overflow: hidden;
    }
  }

  .checklist-disclosure-leave-active {
    pointer-events: none;
  }

  .checklist-disclosure-enter-from,
  .checklist-disclosure-leave-to {
    grid-template-rows: 0fr;
    opacity: 0;
  }

  @media (prefers-reduced-motion: reduce) {
    .checklist-disclosure-enter-active,
    .checklist-disclosure-leave-active {
      transition: none;
    }
  }
</style>
