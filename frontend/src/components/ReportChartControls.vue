<template>
  <div class="mb-4">
    <v-row class="align-center">
      <!-- Часть 1: Надпись "Отчет" с иконкой -->
      <v-col cols="12" md="3" class="d-flex align-center justify-center">
        <div class="d-flex align-center justify-center w-100">
          <v-icon icon="mdi-file-chart" class="mr-3" color="primary" size="40"></v-icon>
          <span class="text-h3 font-weight-bold text-primary">Отчеты</span>
        </div>
      </v-col>
      
      <!-- Часть 2: Кнопки форматов отчетов -->
      <v-col cols="12" md="9">
        <div class="datetime-input">
          <div class="datetime-input__wrapper">
            <div class="datetime-input__fields d-flex" style="height: 40px; gap: 8px; width: 100%;">
              <!-- Кнопка XLSX -->
              <v-btn 
                @click="handleXlsx"
                prepend-icon="mdi-microsoft-excel"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'xlsx' ? activeStyle : inactiveStyle"
              >
                XLSX
              </v-btn>
              
              <!-- Кнопка PDF -->
              <v-btn 
                @click="handlePdf"
                prepend-icon="mdi-file-pdf-box"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'pdf' ? activeStyle : inactiveStyle"
              >
                PDF
              </v-btn>
              
              <!-- Кнопка DOC -->
              <v-btn 
                @click="handleDoc"
                prepend-icon="mdi-file-word-box"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'doc' ? activeStyle : inactiveStyle"
              >
                DOC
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

defineProps({
  loading: {
    type: Boolean,
    default: false
  },
  activeButton: {
    type: String,
    default: null
  }
})

const emit = defineEmits(['xlsx', 'pdf', 'doc'])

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

function handleXlsx() {
  emit('xlsx')
}

function handlePdf() {
  emit('pdf')
}

function handleDoc() {
  emit('doc')
}
</script>