<template>
  <v-card variant="flat" class="flex-shrink-0 mb-2" style="margin-top: -12px;">
    <v-card-actions class="d-flex flex-column pa-3">
      <!-- Кнопка Предпросмотр -->
      <v-btn
        color="primary"
        @click="$emit('preview')"
        :loading="loading"
        :disabled="!canLoadData || selectedPointsCount === 0"
        block
        class="mb-2"
        prepend-icon="mdi-eye"
        variant="flat"
      >
        Предпросмотр
      </v-btn>
      
      <!-- Кнопка Экспорт -->
      <v-btn
        color="primary"
        @click="$emit('export')"
        :disabled="!canExport || selectedPointsCount === 0 || loading || !dataLoaded || filtersChanged"
        block
        class="mb-2"
        prepend-icon="mdi-download"
        variant="flat"
      >
        Экспорт
      </v-btn>
      
      <!-- Кнопка Сброс -->
      <v-btn
        color="grey-darken-1"
        @click="$emit('reset')"
        :disabled="loading"
        block
        prepend-icon="mdi-close-circle-outline"
        variant="outlined"
        class="mb-3"
      >
        Сброс
      </v-btn>
      
      <!-- ПОЛЯ ВВОДА ПЕРИОДА -->
      <div class="w-100 d-flex" style="gap: 8px;">
        <!-- Дата начала -->
        <div class="flex-grow-1" style="flex: 1;">
          <DateTimeInput
            :model-value="startDate"
            @update:model-value="$emit('update:start-date', $event)"
            label="Начало периода"
            :max="endDate"
            :error="datesError"
          />
        </div>
        
        <!-- Дата окончания -->
        <div class="flex-grow-1" style="flex: 1;">
          <DateTimeInput
            :model-value="endDate"
            @update:model-value="$emit('update:end-date', $event)"
            label="Конец периода"
            :min="startDate"
            :error="datesError"
          />
        </div>
      </div>
    </v-card-actions>
  </v-card>
</template>

<script setup>
import { computed } from 'vue'
import DateTimeInput from './DateTimeInput.vue'

const props = defineProps({
  startDate: {
    type: String,
    default: ''
  },
  endDate: {
    type: String,
    default: ''
  },
  loading: {
    type: Boolean,
    default: false
  },
  dataLoaded: {
    type: Boolean,
    default: false
  },
  selectedPointsCount: {
    type: Number,
    default: 0
  },
  filtersChanged: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits([
  'update:start-date',
  'update:end-date', 
  'preview',
  'export',
  'reset'
])

// Проверка возможности генерации
const canLoadData = computed(() => {
  if (!props.startDate || !props.endDate) return false
  
  const start = new Date(props.startDate)
  const end = new Date(props.endDate)
  
  return end > start
})

// Проверка ошибки в датах
const datesError = computed(() => {
  if (!props.startDate || !props.endDate) return false
  
  const start = new Date(props.startDate)
  const end = new Date(props.endDate)
  
  return end <= start
})

// Проверка возможности экспорта - ДОБАВЛЕНА ПРОВЕРКА filtersChanged
const canExport = computed(() => {
  return canLoadData.value && props.dataLoaded && !props.filtersChanged
})
</script>