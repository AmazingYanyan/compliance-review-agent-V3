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
        <div v-if="loadFailed" class="review-data-label">
          <span role="alert">营业执照任务加载失败。</span>
          <ElButton link type="primary" @click="refresh">重试</ElButton>
        </div>
        <span v-else-if="loading" class="review-data-label" role="status">正在加载任务…</span>
      </div>
      <dl v-if="!loading && !loadFailed" class="review-metrics">
        <div
          v-for="(metric, index) in metrics"
          :key="metric.tone"
          class="review-metric"
          :style="{ '--metric-index': index }"
        >
          <dt>
            <span class="review-metric__icon" :class="'review-metric__icon--' + metric.tone">
              <ElIcon aria-hidden="true"><component :is="metric.icon" /></ElIcon>
            </span>
            <span>{{ metric.label }}</span>
          </dt>
          <dd>
            <Transition name="dashboard-number" mode="out-in">
              <span :key="metric.count">{{ metric.count }}</span>
            </Transition>
          </dd>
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
      <ul v-if="!loading && !loadFailed && recentTasks.length" class="review-queue__list">
        <li v-for="task in recentTasks" :key="task.id">
          <RouterLink
            class="review-queue__row"
            :to="{ name: 'LicenseWorkbench', params: { taskId: task.id } }"
          >
            <span class="review-queue__file"
              ><ElIcon aria-hidden="true"><OfficeBuilding /></ElIcon
            ></span>
            <span class="review-queue__name">
              <strong>{{ task.companyName }}</strong>
              <small>{{ task.typeLabel }} · 营业执照</small>
            </span>
            <time :datetime="task.createdAt">{{ formatTaskTime(task.createdAt) }}</time>
            <span class="review-status" :data-status="task.status">{{ task.statusLabel }}</span>
            <ElIcon aria-hidden="true" class="review-queue__arrow"><ArrowRight /></ElIcon>
          </RouterLink>
        </li>
      </ul>
      <p v-else-if="!loading && !loadFailed" class="review-queue__empty">{{
        t('dashboard.empty')
      }}</p>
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
  import { formatTaskTime } from '@/mock/tasks'
  import { useTaskDirectory } from '@/hooks/core/useTaskDirectory'

  defineOptions({ name: 'DashboardWorkbench' })

  const { t } = useI18n()
  const { tasks, loading, loadFailed, refresh } = useTaskDirectory()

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
    align-content: start;
    max-width: 1360px;
    padding: 6px 0 24px;
    margin-inline: auto;
    color: var(--review-ink);
  }

  .review-hero {
    position: relative;
    min-height: 228px;
    padding: 32px 36px;
    overflow: hidden;
    color: #fff;
    background: linear-gradient(113deg, #102840 18%, #13394f 62%, #075d59);
    isolation: isolate;
    border-radius: 18px;
  }

  .review-hero__content {
    position: relative;
    z-index: 1;
  }

  .review-hero__product {
    font-size: 13px;
    font-weight: 600;
    color: #a5e7da;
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
    font-size: 14px;
    line-height: 1.65;
    color: #d8e7ed;
  }

  .review-hero__action {
    display: inline-flex;
    gap: 12px;
    align-items: center;
    min-height: 38px;
    padding: 0 15px;
    margin-top: 22px;
    font-size: 13px;
    font-weight: 700;
    color: #083c37;
    background: #b1f1df;
    border-radius: 8px;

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
    gap: 11px;
    align-content: center;
    width: 115px;
    height: 139px;
    padding: 0 21px;
    font-size: 25px;
    color: #b1f1df;
    background: linear-gradient(145deg, #29666a, #173e52 92%);
    border: 1px solid rgb(172 240 228 / 65%);
    border-radius: 15px;
    box-shadow:
      13px 13px 0 -2px #1e5e63,
      13px 13px 0 -1px rgb(172 240 228 / 32%);

    > span {
      height: 2px;
      background: rgb(172 240 228 / 44%);
      border-radius: 1px;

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
    place-items: center;
    width: 43px;
    aspect-ratio: 1;
    color: #0b514a;
    background: #b1f1df;
    border-radius: 12px;
  }

  .review-section-heading {
    display: flex;
    gap: 12px;
    align-items: center;
    justify-content: space-between;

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
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 12px;
    align-items: center;
    min-width: 0;
    min-height: 64px;
    padding: 12px 16px;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 13px;
    transition:
      border-color 180ms ease,
      box-shadow 180ms ease,
      transform 180ms ease;
    animation: dashboard-metric-in 220ms ease backwards;
    animation-delay: calc(var(--metric-index) * 35ms);

    @media (hover: hover) {
      &:hover {
        border-color: var(--el-color-primary-light-7);
        box-shadow: 0 4px 12px color-mix(in srgb, var(--review-ink) 7%, transparent);
        transform: translateY(-2px);
      }
    }

    dt {
      display: flex;
      gap: 9px;
      align-items: center;
      font-size: 13px;
      color: var(--review-muted);
    }

    dd {
      min-width: 1ch;
      margin: 0;
      font-size: clamp(20px, 2.5vw, 27px);
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      line-height: 1;
      text-align: end;

      span {
        display: block;
      }
    }
  }

  @keyframes dashboard-metric-in {
    from {
      opacity: 0;
      translate: 0 4px;
    }

    to {
      opacity: 1;
      translate: 0;
    }
  }

  .dashboard-number-enter-active,
  .dashboard-number-leave-active {
    transition:
      opacity 120ms ease,
      translate 120ms ease;
  }

  .dashboard-number-enter-from,
  .dashboard-number-leave-to {
    opacity: 0;
    translate: 0 3px;
  }

  @media (prefers-reduced-motion: reduce) {
    .review-metric,
    .dashboard-number-enter-active,
    .dashboard-number-leave-active {
      transition: none;
      animation: none;
    }

    .review-metric:hover {
      transform: none;
    }
  }

  .review-metric__icon,
  .review-queue__file {
    display: grid;
    flex: none;
    place-items: center;
    width: 34px;
    height: 34px;
    font-size: 17px;
    color: var(--review-accent);
    background: var(--review-soft);
    border-radius: 9px;
  }

  .review-metric__icon--pending {
    color: var(--review-pending-ink);
    background: var(--review-pending-bg);
  }

  .review-metric__icon--in_review {
    color: var(--review-active-ink);
    background: var(--review-active-bg);
  }

  .review-metric__icon--completed {
    color: var(--review-accent);
    background: var(--review-soft);
  }

  .review-queue {
    padding: 18px 20px 4px;
    background: var(--review-surface);
    border: 1px solid var(--review-line);
    border-radius: 14px;
  }

  .review-queue__all {
    display: inline-flex;
    gap: 6px;
    align-items: center;
    font-size: 13px;
    font-weight: 600;
    color: var(--review-accent);
  }

  .review-queue__list {
    margin-top: 10px;
  }

  .review-queue__row {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto minmax(64px, max-content) auto;
    gap: 13px;
    align-items: center;
    min-height: 61px;
    padding: 8px 4px;
    color: var(--review-ink);
    border-top: 1px solid var(--review-line);

    &:hover {
      color: var(--review-accent);
      background: var(--review-canvas);
    }

    time,
    small {
      font-size: 12px;
      color: var(--review-muted);
    }
  }

  .review-queue__name {
    display: grid;
    gap: 4px;

    strong {
      overflow: hidden;
      font-size: 14px;
      font-weight: 600;
      text-overflow: ellipsis;
      white-space: nowrap;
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

  @media (width <= 640px) {
    .dashboard-page {
      gap: 18px;
    }

    .review-hero {
      min-height: 0;
      padding: 25px 20px;
    }

    .review-hero__illustration {
      inset-inline-start: 48%;
      opacity: 0.24;
      transform: translateX(18%);
    }

    .review-metrics {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }

    .review-metric {
      gap: 6px;
      min-height: 56px;
      padding: 8px;

      dt {
        gap: 5px;
      }
    }

    .review-metric__icon {
      width: 26px;
      height: 26px;
      font-size: 14px;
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
