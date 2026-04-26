<template>
  <div class="fill-height d-flex flex-column" style="min-height: 0;">
    <!-- ВНЕШНИЙ КОНТЕЙНЕР -->
    <div class="moisture-container-wrapper flex-grow-1" style="min-height: 0; overflow: hidden;">
      
      <!-- ВНУТРЕННИЙ КОНТЕЙНЕР СО СКРОЛЛОМ -->
      <div class="moisture-container" style="position: absolute; top: 0; left: 0; right: 0; bottom: 0; overflow-y: auto; padding: 8px;">
        
        <!-- Форма ввода -->
        <v-form ref="formRef" @submit.prevent="calculate" autocomplete="off">
          <v-row>
            <!-- Температура точки росы -->
            <v-col cols="12" md="6">
              <v-text-field
                v-model="dewPoint"
                label="Температура точки росы"
                type="number"
                step="0.1"
                suffix="°C"
                :rules="[
                  v => !!v || 'Введите значение',
                  v => (v >= -50 && v <= 50) || 'Диапазон: от -50 до 50°C'
                ]"
                variant="outlined"
                density="comfortable"
                hide-details="auto"
                autocomplete="off"
                autofill="off"
              >
                <template v-slot:prepend-inner>
                  <v-icon icon="mdi-thermometer" color="primary"></v-icon>
                </template>
              </v-text-field>
            </v-col>
            
            <!-- Объём газа -->
            <v-col cols="12" md="6">
              <v-text-field
                v-model="gasVolume"
                label="Объём газа"
                type="number"
                step="0.1"
                suffix="м³"
                :rules="[
                  v => !!v || 'Введите значение',
                  v => v > 0 || 'Объём должен быть больше 0',
                  v => v <= 1000000 || 'Максимум 1 000 000 м³'
                ]"
                variant="outlined"
                density="comfortable"
                hide-details="auto"
                autocomplete="off"
                autofill="off"
              >
                <template v-slot:prepend-inner>
                  <v-icon icon="mdi-gas-cylinder" color="primary"></v-icon>
                </template>
              </v-text-field>
            </v-col>
          </v-row>

          <!-- Кнопка расчёта -->
          <div class="d-flex justify-center mt-6">
            <v-btn
              color="primary"
              type="submit"
              :loading="loading"
              :disabled="loading"
              size="large"
              prepend-icon="mdi-calculator"
            >
              Рассчитать
            </v-btn>
          </div>
        </v-form>

        <!-- Сообщения об ошибке -->
        <v-alert
          v-if="error"
          type="error"
          variant="tonal"
          class="mt-4"
        >
          {{ error }}
        </v-alert>

      </div> <!-- Конец внутреннего контейнера -->
    </div> <!-- Конец внешнего контейнера -->
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { apiService } from '@/services/api'

const dewPoint = ref('')
const gasVolume = ref('')
const loading = ref(false)
const error = ref('')
const formRef = ref(null)

async function calculate() {
  const { valid } = await formRef.value.validate()
  if (!valid) return

  loading.value = true
  error.value = ''

  try {
    const response = await apiService.calculateMoisture({
      dew_point: parseFloat(dewPoint.value),
      gas_volume: parseFloat(gasVolume.value)
    })

    if (response.success) {
      // Эмитим результаты в родительский компонент
      emit('calculated', response.results)
    } else {
      error.value = response.error || 'Ошибка при расчёте'
    }
  } catch (err) {
    error.value = err.message || 'Ошибка подключения к серверу'
  } finally {
    loading.value = false
  }
}

const emit = defineEmits(['calculated'])
</script>

<style scoped>
.moisture-container-wrapper {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  position: relative;
}

.moisture-container {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 4px;
  padding: 8px;
  overflow-y: auto;
  overflow-x: hidden;
}

/* Стили скролла */
.moisture-container::-webkit-scrollbar {
  width: 6px;
}

.moisture-container::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.moisture-container::-webkit-scrollbar-thumb {
  background: #888;
  border-radius: 3px;
}

.moisture-container::-webkit-scrollbar-thumb:hover {
  background: #555;
}
</style>