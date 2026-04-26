<template>
  <div class="mb-4">
    <v-row class="align-center">
      <!-- Часть 1: Надпись "Калькулятор" с иконкой над ЛЕВОЙ колонкой -->
      <v-col cols="12" md="3" class="d-flex align-center justify-center">
        <div class="d-flex align-center justify-center w-100">
          <v-icon icon="mdi-calculator" class="mr-3" color="primary" size="40"></v-icon>
          <span class="text-h3 font-weight-bold text-primary">Калькулятор</span>
        </div>
      </v-col>
      
      <!-- Часть 2: Кнопки над ПРАВОЙ колонкой -->
      <v-col cols="12" md="9">
        <div class="datetime-input">
          <div class="datetime-input__wrapper">
            <div class="datetime-input__fields d-flex" style="height: 40px; gap: 8px; width: 100%;">
              <!-- Кнопка Калькулятор влаги -->
              <v-btn 
                @click="handleMoisture"
                prepend-icon="mdi-water"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'moisture' ? activeStyle : inactiveStyle"
              >
                Калькулятор влаги
              </v-btn>
              
              <!-- Кнопка Калькулятор смеси -->
              <v-btn 
                @click="handleMixture"
                prepend-icon="mdi-mix"
                :disabled="loading"
                variant="flat"
                height="40"
                class="flex-grow-1 flex-shrink-0"
                :style="activeButton === 'mixture' ? activeStyle : inactiveStyle"
              >
                Калькулятор смеси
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
    default: 'moisture'
  }
})

const emit = defineEmits(['moisture', 'mixture'])

const activeStyle = ref({
  borderRadius: '3px',
  flex: '1 1 0',
  minWidth: '0',
  backgroundColor: 'white',
  color: '#1976D2',
  border: '1px solid #1976D2'
})

const inactiveStyle = ref({
  borderRadius: '3px',
  flex: '1 1 0',
  minWidth: '0',
  backgroundColor: '#1976D2',
  color: 'white'
})

function handleMoisture() {
  emit('moisture')
}

function handleMixture() {
  emit('mixture')
}
</script>