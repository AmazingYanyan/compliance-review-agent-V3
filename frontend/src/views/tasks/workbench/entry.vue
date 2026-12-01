<template>
  <div class="review-entry">
    <header class="review-entry__heading">
      <h1>核对工作台</h1>
      <p>选择一项任务，进入材料核对。</p>
    </header>

    <section class="review-entry__panel" aria-labelledby="review-task-picker">
      <h2 id="review-task-picker">选择任务</h2>
      <p v-if="loadFailed" role="alert"
        >营业执照任务加载失败。 <button type="button" @click="refresh">重试</button></p
      >
      <p v-else-if="loading" role="status">正在加载任务…</p>
      <ul v-else-if="tasks.length" class="review-entry__tasks">
        <li v-for="task in tasks" :key="task.id">
          <RouterLink
            class="review-entry__task"
            :to="{ name: 'LicenseWorkbench', params: { taskId: task.id } }"
          >
            <span class="review-entry__icon">
              <ElIcon aria-hidden="true"><OfficeBuilding /></ElIcon>
            </span>
            <span class="review-entry__task-info">
              <strong>{{ task.companyName }}</strong>
              <small>{{ task.typeLabel }} · {{ task.materialCount }} 份材料</small>
            </span>
            <span class="review-status" :data-status="task.status">
              {{ task.statusLabel }}
            </span>
            <ElIcon class="review-entry__arrow" aria-hidden="true"><ArrowRight /></ElIcon>
          </RouterLink>
        </li>
      </ul>
      <div v-else class="review-entry__empty">
        <p>暂无可核对的任务</p>
        <RouterLink :to="{ name: 'TaskCreate' }">新建任务</RouterLink>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
  import { ArrowRight, OfficeBuilding } from '@element-plus/icons-vue'
  import { useTaskDirectory } from '@/hooks/core/useTaskDirectory'

  defineOptions({ name: 'ReviewWorkbenchEntry' })

  const { tasks, loading, loadFailed, refresh } = useTaskDirectory()
</script>

<style lang="scss" scoped>
  .review-entry {
    max-width: 980px;
    padding: 18px 0 28px;
    margin-inline: auto;
    color: var(--review-ink);
  }

  .review-entry__heading {
    margin-bottom: 18px;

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

  .review-entry__panel {
    padding: 17px 20px 6px;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 13px;

    h2 {
      margin: 0 0 12px;
      font-size: 16px;
      font-weight: 700;
    }
  }

  .review-entry__tasks {
    padding: 0;
    margin: 0;
    list-style: none;
  }

  .review-entry__task {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto auto;
    gap: 12px;
    align-items: center;
    min-height: 64px;
    padding: 8px 5px;
    color: var(--review-ink);
    border-top: 1px solid var(--review-line);

    &:hover {
      color: var(--review-accent);
      background: var(--review-canvas);
    }
  }

  .review-entry__icon {
    display: grid;
    place-items: center;
    width: 34px;
    height: 34px;
    font-size: 17px;
    color: var(--review-accent);
    background: var(--review-soft);
    border-radius: 8px;
  }

  .review-entry__task-info {
    display: grid;
    gap: 4px;

    strong {
      font-size: 14px;
      font-weight: 600;
      overflow-wrap: anywhere;
    }

    small {
      font-size: 12px;
      color: var(--review-muted);
    }
  }

  .review-entry__arrow {
    color: var(--review-muted);
  }

  .review-entry__empty {
    padding: 20px 0 28px;
    color: var(--review-muted);
    text-align: center;

    a {
      color: var(--review-accent);
      text-decoration: underline;
    }
  }

  @media (width <= 600px) {
    .review-entry__panel {
      padding-inline: 12px;
    }

    .review-entry__task {
      gap: 7px;
    }
  }
</style>
