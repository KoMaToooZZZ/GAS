<template>
  <div class="mb-4">
    <v-row class="align-center">
      <!-- Часть 1: Надпись "Мониторинг" с иконкой -->
      <v-col cols="12" md="3" class="d-flex align-center justify-center">
        <div class="d-flex align-center justify-center w-100">
          <v-icon icon="mdi-monitor-dashboard" class="mr-3" color="primary" size="40"></v-icon>
          <span class="text-h3 font-weight-bold text-primary">Мониторинг</span>
        </div>
      </v-col>
      
      <!-- Часть 2,3,4: Кнопки График, Real-time, Таблица -->
      <v-col cols="12" md="9">
        <div class="datetime-input">
          <div class="datetime-input__wrapper">
            <div class="datetime-input__fields d-flex" style="height: 40px; gap: 8px; width: 100%;">
              <!-- Кнопка График - БЕЛАЯ (активная) -->
              <v-btn 
                @click="handleChart"
                prepend-icon="mdi-chart-line"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'chart' ? activeStyle : inactiveStyle"
              >
                График
              </v-btn>
              
              <!-- Кнопка Real-time - СИНЯЯ (неактивная) -->
              <v-btn 
                @click="handleReport"
                prepend-icon="mdi-chart-line"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'report' ? activeStyle : inactiveStyle"
              >
                Real-time
              </v-btn>
              
              <!-- Кнопка Таблица - СИНЯЯ (неактивная) -->
              <v-btn 
                @click="handleTable"
                prepend-icon="mdi-table"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'table' ? activeStyle : inactiveStyle"
              >
                Таблица
              </v-btn>
            </div>
          </div>
        </div>
      </v-col>
    </v-row>
  </div>
</template>

<script setup>
import { defineProps, defineEmits, ref } from 'vue'

const props = defineProps({
  loading: {
    type: Boolean,
    default: false
  },
  activeButton: {
    type: String,
    default: 'chart'
  }
})

const emit = defineEmits(['chart', 'table', 'report'])

// Стиль для АКТИВНОЙ кнопки (БЕЛАЯ)
const activeStyle = ref({
  borderRadius: '3px',
  flex: '1 1 0',
  minWidth: '0',
  backgroundColor: 'white',
  color: '#1976D2',
  border: '1px solid #1976D2'
})

// Стиль для НЕАКТИВНОЙ кнопки (СИНЯЯ)
const inactiveStyle = ref({
  borderRadius: '3px',
  flex: '1 1 0',
  minWidth: '0',
  backgroundColor: '#1976D2',
  color: 'white'
})

function handleChart() {
  emit('chart')
}

function handleTable() {
  emit('table')
}

function handleReport() {
  emit('report')
}
</script>