<template>
  <div class="dashboard-page">
    <section class="review-hero" aria-labelledby="review-title">
      <div class="review-hero__content">
        <p class="review-hero__product">{{ t('dashboard.product') }}</p>
        <h1 id="review-title">{{ t('dashboard.title') }}</h1>
        <p class="review-hero__description">{{ t('dashboard.subtitle') }}</p>
        <RouterLink class="review-hero__action" :to="{ name: 'TaskList' }">
          {{ t('dashboard.openTasks') }} <ElIcon><ArrowRight /></ElIcon>
        </RouterLink>
      </div>
      <div class="review-hero__illustration" aria-hidden="true">
        <div class="review-hero__orbit"></div>
        <div class="review-hero__document">
          <ElIcon><Document /></ElIcon>
          <span></span><span></span><span></span>
          <div class="review-hero__check"
            ><ElIcon><Check /></ElIcon
          ></div>
        </div>
      </div>
    </section>

    <section class="review-overview" aria-labelledby="overview-title">
      <div class="review-section-heading">
        <h2 id="overview-title">{{ t('dashboard.overview') }}</h2>
        <span class="review-data-label">{{ t('dashboard.sampleData') }}</span>
      </div>
      <dl class="review-metrics">
        <div v-for="metric in metrics" :key="metric.label" class="review-metric">
          <dt>
            <span class="review-metric__icon" :class="'review-metric__icon--' + metric.tone">
              <ElIcon aria-hidden="true"><component :is="metric.icon" /></ElIcon>
            </span>
            {{ metric.label }}
          </dt>
          <dd>{{ metric.count }}</dd>
        </div>
      </dl>
    </section>

    <section class="review-queue" aria-labelledby="recent-title">
      <div class="review-section-heading">
        <h2 id="recent-title">{{ t('dashboard.recentTasks') }}</h2>
        <RouterLink class="review-queue__all" :to="{ name: 'TaskList' }">
          {{ t('dashboard.viewAll') }} <ElIcon><ArrowRight /></ElIcon>
        </RouterLink>
      </div>
      <ul v-if="recentTasks.length" class="review-queue__list">
        <li v-for="task in recentTasks" :key="task.id">
          <RouterLink
            class="review-queue__row"
            :to="{ name: 'TaskWorkbench', params: { taskId: task.id } }"
          >
            <span class="review-queue__file"
              ><ElIcon aria-hidden="true"><OfficeBuilding /></ElIcon
            ></span>
            <span class="review-queue__name">
              <strong>{{ task.companyName }}</strong>
              <small>{{ task.id }} · {{ t('dashboard.customerType.' + task.customerType) }}</small>
            </span>
            <time :datetime="task.createdAt">{{ formatTaskTime(task.createdAt) }}</time>
            <span class="review-status" :data-status="task.status">{{
              t('dashboard.status.' + task.status)
            }}</span>
            <ElIcon aria-hidden="true" class="review-queue__arrow"><ArrowRight /></ElIcon>
          </RouterLink>
        </li>
      </ul>
      <p v-else class="review-queue__empty">{{ t('dashboard.empty') }}</p>
    </section>
  </div>
</template>

<script setup lang="ts">
  import {
    ArrowRight,
    Check,
    CircleCheck,
    Clock,
    Document,
    Files,
    OfficeBuilding,
    Reading
  } from '@element-plus/icons-vue'
  import { useI18n } from 'vue-i18n'
  import { formatTaskTime, listAllTasks, type ReviewTask } from '@/mock/tasks'

  defineOptions({ name: 'DashboardWorkbench' })

  const { t } = useI18n()
  const tasks = shallowRef<ReviewTask[]>([])
  const refreshTasks = () => {
    tasks.value = listAllTasks()
  }
  onMounted(refreshTasks)
  onActivated(refreshTasks)

  const recentTasks = computed(() =>
    [...tasks.value].sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt)).slice(0, 4)
  )

  const metrics = computed(() => {
    const counts = { pending: 0, in_review: 0, completed: 0 }
    for (const task of tasks.value) counts[task.status]++

    return [
      { label: t('dashboard.allTasks'), count: tasks.value.length, tone: 'total', icon: Files },
      { label: t('dashboard.status.pending'), count: counts.pending, tone: 'pending', icon: Clock },
      {
        label: t('dashboard.status.in_review'),
        count: counts.in_review,
        tone: 'in_review',
        icon: Reading
      },
      {
        label: t('dashboard.status.completed'),
        count: counts.completed,
        tone: 'completed',
        icon: CircleCheck
      }
    ]
  })
</script>

<style lang="scss" scoped>
  .dashboard-page {
    display: grid;
    gap: 24px;
    max-width: 1360px;
    margin-inline: auto;
    padding: 6px 0 24px;
    color: var(--review-ink);
  }

  .review-hero {
    position: relative;
    isolation: isolate;
    overflow: hidden;
    min-height: 228px;
    padding: 32px 36px;
    border-radius: 18px;
    color: #fff;
    background: linear-gradient(113deg, #102840 18%, #13394f 62%, #075d59);
  }

  .review-hero__content {
    position: relative;
    z-index: 1;
  }

  .review-hero__product {
    color: #a5e7da;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.08em;
  }

  .review-hero h1 {
    margin-top: 8px;
    font-size: clamp(29px, 3vw, 40px);
    font-weight: 700;
    line-height: 1.2;
  }

  .review-hero__description {
    margin-top: 10px;
    color: #d8e7ed;
    font-size: 14px;
    line-height: 1.65;
  }

  .review-hero__action {
    display: inline-flex;
    align-items: center;
    gap: 12px;
    min-height: 38px;
    margin-top: 22px;
    padding: 0 15px;
    border-radius: 8px;
    background: #b1f1df;
    color: #083c37;
    font-size: 13px;
    font-weight: 700;

    &:hover {
      background: #d1faee;
    }
  }

  .review-hero__illustration {
    position: absolute;
    inset: 0 0 0 52%;
    display: grid;
    place-items: center;
    pointer-events: none;
    background-image:
      linear-gradient(to right, rgb(172 240 228 / 10%) 1px, transparent 1px),
      linear-gradient(to bottom, rgb(172 240 228 / 10%) 1px, transparent 1px);
    background-size: 29px 29px;
    mask-image: linear-gradient(90deg, transparent, #000 34%);
  }

  .review-hero__orbit {
    position: absolute;
    width: 245px;
    aspect-ratio: 1;
    border: 1px solid rgb(172 240 228 / 28%);
    border-radius: 50%;
    box-shadow:
      0 0 0 24px rgb(172 240 228 / 5%),
      inset 0 0 45px rgb(124 244 221 / 9%);
  }

  .review-hero__document {
    position: relative;
    display: grid;
    align-content: center;
    gap: 11px;
    width: 115px;
    height: 139px;
    padding: 0 21px;
    border: 1px solid rgb(172 240 228 / 65%);
    border-radius: 15px;
    background: linear-gradient(145deg, #29666a, #173e52 92%);
    box-shadow:
      13px 13px 0 -2px #1e5e63,
      13px 13px 0 -1px rgb(172 240 228 / 32%);
    color: #b1f1df;
    font-size: 25px;

    > span {
      height: 2px;
      border-radius: 1px;
      background: rgb(172 240 228 / 44%);

      &:last-of-type {
        width: 66%;
      }
    }
  }

  .review-hero__check {
    position: absolute;
    right: -23px;
    bottom: -10px;
    display: grid;
    width: 43px;
    aspect-ratio: 1;
    place-items: center;
    border-radius: 12px;
    background: #b1f1df;
    color: #0b514a;
  }

  .review-section-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;

    h2 {
      font-size: 17px;
      font-weight: 700;
    }
  }

  .review-metrics {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    margin: 12px 0 0;
  }

  .review-metric {
    min-width: 0;
    padding: 16px 18px;
    border: 1px solid var(--review-line);
    border-radius: 13px;
    background: var(--review-surface);

    dt {
      display: flex;
      align-items: center;
      gap: 9px;
      color: var(--review-muted);
      font-size: 13px;
    }

    dd {
      margin: 8px 0 0;
      font-size: 29px;
      font-weight: 700;
      line-height: 1.2;
      font-variant-numeric: tabular-nums;
    }
  }

  .review-metric__icon,
  .review-queue__file {
    display: grid;
    flex: none;
    width: 34px;
    height: 34px;
    place-items: center;
    border-radius: 9px;
    background: var(--review-soft);
    color: var(--review-accent);
    font-size: 17px;
  }

  .review-metric__icon--pending {
    color: var(--el-color-warning);
    background: var(--el-color-warning-light-9);
  }

  .review-metric__icon--in_review {
    color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);
  }

  .review-metric__icon--completed {
    color: var(--el-color-success);
    background: var(--el-color-success-light-9);
  }

  .review-queue {
    padding: 18px 20px 4px;
    border: 1px solid var(--review-line);
    border-radius: 14px;
    background: var(--review-surface);
  }

  .review-queue__all {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--review-accent);
    font-size: 13px;
    font-weight: 600;
  }

  .review-queue__list {
    margin-top: 10px;
  }

  .review-queue__row {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto minmax(64px, max-content) auto;
    align-items: center;
    gap: 13px;
    min-height: 61px;
    padding: 8px 4px;
    border-top: 1px solid var(--review-line);
    color: var(--review-ink);

    &:hover {
      background: var(--review-canvas);
      color: var(--review-accent);
    }

    time,
    small {
      color: var(--review-muted);
      font-size: 12px;
    }
  }

  .review-queue__name {
    display: grid;
    gap: 4px;

    strong {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-size: 14px;
      font-weight: 600;
    }
  }

  .review-queue__arrow {
    color: var(--review-muted);
  }

  .review-queue__empty {
    padding: 38px 0;
    color: var(--review-muted);
    text-align: center;
  }

  @media (max-width: 640px) {
    .dashboard-page {
      gap: 18px;
    }

    .review-hero {
      min-height: 0;
      padding: 25px 20px;
    }

    .review-hero__illustration {
      opacity: 0.24;
      inset-inline-start: 48%;
      transform: translateX(18%);
    }

    .review-metrics {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }

    .review-metric {
      padding: 12px;
    }

    .review-queue {
      padding-inline: 12px;
    }

    .review-queue__row {
      grid-template-columns: auto minmax(0, 1fr) auto;
      gap: 8px;

      time,
      .review-queue__arrow {
        display: none;
      }
    }
  }
</style>
