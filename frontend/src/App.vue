<template>
  <!-- Убираем @page-change, используем router-view -->
  <MainLayout>
    <router-view /> <!-- Это покажет текущую страницу из роутера -->
  </MainLayout>
</template>

<script setup>
// Импортируем только MainLayout
// Компоненты страниц теперь управляются роутером
import MainLayout from '@/layouts/MainLayout.vue'
</script>