<template>
  <header class="review-page-header">
    <div class="review-page-header__heading">
      <span class="review-page-header__icon" aria-hidden="true">
        <ArtSvgIcon :icon="icon" />
      </span>
      <h1>{{ title }}</h1>
    </div>
    <slot name="actions" />
  </header>
</template>

<script setup lang="ts">
  defineProps<{ title: string; icon: string }>()
</script>

<style scoped lang="scss">
  .review-page-header,
  .review-page-header__heading {
    display: flex;
    align-items: center;
  }

  .review-page-header {
    gap: 12px;
    justify-content: space-between;
    padding: 16px 24px;
    margin-bottom: 20px;
    color: #f1f8fc;
    background: linear-gradient(108deg, #10283e, #194654);
    border-radius: 14px;
  }

  .review-page-header__heading {
    gap: 16px;
    min-width: 0;

    h1 {
      margin: 0;
      font-size: clamp(22px, 3vw, 28px);
      font-weight: 700;
      overflow-wrap: anywhere;
    }
  }

  .review-page-header__icon {
    display: grid;
    flex-shrink: 0;
    place-items: center;
    width: 38px;
    height: 38px;
    font-size: 21px;
    color: #b8f0e4;
    background: rgb(185 240 229 / 13%);
    border-radius: 12px;
  }

  @media (width <= 680px) {
    .review-page-header {
      flex-wrap: wrap;
      padding: 12px 16px;
    }

    .review-page-header__heading {
      gap: 10px;
    }
  }
</style>
