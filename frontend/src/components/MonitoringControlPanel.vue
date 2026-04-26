<template>
  <v-card variant="flat" class="flex-shrink-0 mb-2" style="margin-top: -12px;">
    <v-card-actions class="d-flex flex-column pa-3">
      <!-- Кнопка Загрузка -->
      <v-btn
        color="primary"
        @click="$emit('load-data')"
        :loading="loading"
        :disabled="!canLoadData || selectedPointsCount === 0"
        block
        class="mb-2"
        prepend-icon="mdi-arrow-down-circle"
        variant="flat"
      >
        Загрузка
      </v-btn>
      
      <!-- Кнопка Отчет - С ДОБАВЛЕННОЙ ПРОВЕРКОЙ filtersChanged -->
      <v-btn
        color="primary"
        @click="goToReports"
        :disabled="!canLoadData || selectedPointsCount === 0 || loading || !dataLoaded || filtersChanged"
        block
        class="mb-2"
        prepend-icon="mdi-file-chart"
        variant="flat"
      >
        Отчет
      </v-btn>
      
      <!-- Кнопка Сброс -->
      <v-btn
        color="grey-darken-1"
        @click="$emit('reset-filters')"
        :disabled="loading"
        block
        prepend-icon="mdi-close-circle-outline"
        variant="outlined"
        class="mb-3"
      >
        Сброс
      </v-btn>
      
      <!-- ПОЛЯ ВВОДА ПЕРИОДА В ОДНОЙ СТРОКЕ -->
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
import { useRouter } from 'vue-router'
import DateTimeInput from './DateTimeInput.vue'

const router = useRouter()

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
  'load-data',
  'reset-filters'
])

// Компьютед для проверки возможности загрузки - ДОБАВЛЕНА ПРОВЕРКА НА КОРРЕКТНОСТЬ ДАТ
const canLoadData = computed(() => {
  if (!props.startDate || !props.endDate) {
    return false
  }
  
  const start = new Date(props.startDate)
  const end = new Date(props.endDate)
  
  // Проверяем что дата окончания позже даты начала (равные даты считаем ошибкой)
  return end > start
})

// Компьютед для определения ошибки в датах - ДОБАВЛЕН НОВЫЙ
const datesError = computed(() => {
  if (!props.startDate || !props.endDate) {
    return false // Нет ошибки если даты не заполнены
  }
  
  const start = new Date(props.startDate)
  const end = new Date(props.endDate)
  
  // Ошибка если дата окончания раньше или равна дате начала
  return end <= start
})

// Функция перехода на страницу отчетов - С ДОБАВЛЕННОЙ ПРОВЕРКОЙ filtersChanged
function goToReports() {
  if (canLoadData.value && 
      props.selectedPointsCount > 0 && 
      props.dataLoaded && 
      !props.filtersChanged) {
    router.push({ name: 'reports' })
  }
}
</script>