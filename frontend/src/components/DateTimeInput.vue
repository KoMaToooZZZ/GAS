<template>
  <v-text-field
    v-model="localValue"
    :label="label"
    type="datetime-local"
    :min="min"
    :max="max"
    :error="error" 
    density="compact"
    variant="outlined"
    hide-details="auto"
    @update:model-value="handleInput"
    @blur="handleBlur"
    ref="textFieldRef"
    style="width: 215px;"
  ></v-text-field>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  },
  label: {
    type: String,
    default: 'Дата и время'
  },
  min: {
    type: String,
    default: ''
  },
  max: {
    type: String,
    default: ''
  },
  required: {
    type: Boolean,
    default: false
  },
  error: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'change', 'validation'])

const localValue = ref('')

// Инициализация из modelValue
watch(() => props.modelValue, (newValue) => {
  if (newValue !== localValue.value) {
    localValue.value = newValue || ''
  }
}, { immediate: true })

// Обработка ввода
function handleInput(value) {
  localValue.value = value
  emit('update:modelValue', value)
  emit('change', value)
  emit('validation', true)
}

// Обработка blur
function handleBlur() {
  emit('validation', true)
}

// Функция для внешнего вызова
function validate() {
  emit('validation', true)
  return true
}

// Экспортируем метод validate для внешнего вызова
defineExpose({ validate })
</script>