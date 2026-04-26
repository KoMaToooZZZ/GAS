<template>
  <v-app>
    <v-app-bar color="primary" height="60" app>
      <v-app-bar-title class="d-flex align-center">
        <v-icon icon="mdi-chart-line" class="mr-2" size="36"></v-icon>
        <span class="text-h6 font-weight-medium">Система контроля влажности газа</span>
      </v-app-bar-title>
      
      <v-spacer></v-spacer>
      
      <v-btn :to="{ name: 'home' }" variant="text" class="text-white">
        <v-icon icon="mdi-home" class="mr-2"></v-icon>Главная
      </v-btn>
      <v-btn :to="{ name: 'monitoring' }" variant="text" class="text-white ml-2">
        <v-icon icon="mdi-monitor-dashboard" class="mr-2"></v-icon>Мониторинг
      </v-btn>
      <v-btn :to="{ name: 'calculator' }" variant="text" class="text-white ml-2">
        <v-icon icon="mdi-calculator" class="mr-2"></v-icon>Калькулятор
      </v-btn>
      <v-btn :to="{ name: 'reports' }" variant="text" class="text-white ml-2">
        <v-icon icon="mdi-file-chart" class="mr-2"></v-icon>Отчеты
      </v-btn>
    </v-app-bar>

    <v-main class="fill-height">
      <slot />
    </v-main>

    <!-- ФУТЕР БЕЗ ЛОГО, ТЕКСТ СПРАВА -->
    <v-footer color="primary" height="36" app class="px-4">
      <v-spacer></v-spacer>
      <span class="text-white text-caption">
        ООО "Газпром трансгаз Ухта" © 2026
      </span>
    </v-footer>
  </v-app>
</template>

<script setup>
// Пустой скрипт
</script>

<style scoped>
/* Нет стилей */
</style>