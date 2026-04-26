<template>
  <div class="fill-height d-flex flex-column" style="min-height: 0;">
    <!-- ВНЕШНИЙ КОНТЕЙНЕР -->
    <div class="mixture-container-wrapper flex-grow-1" style="min-height: 0; overflow: hidden;">
      
      <!-- ВНУТРЕННИЙ КОНТЕЙНЕР СО СКРОЛЛОМ -->
      <div class="mixture-container" style="position: absolute; top: 0; left: 0; right: 0; bottom: 0; overflow-y: auto; padding: 8px;">
        
        <!-- Весь контент калькулятора -->
        <!-- Сообщение о количестве потоков -->
        <v-alert v-if="streams.length < 2" type="warning" variant="tonal" class="mb-4">
          <v-icon icon="mdi-alert" class="mr-2"></v-icon>
          Для расчёта смеси необходимо минимум 2 потока газа
        </v-alert>

        <!-- Управление потоками -->
        <div class="d-flex align-center mb-4">
          <v-btn
            color="primary"
            variant="outlined"
            @click="addStream"
            prepend-icon="mdi-plus"
            size="small"
            :disabled="streams.length >= 10"
          >
            Добавить поток
          </v-btn>
          <v-btn
            color="error"
            variant="outlined"
            @click="removeStream"
            prepend-icon="mdi-minus"
            size="small"
            class="ml-2"
            :disabled="streams.length <= 2"
          >
            Удалить поток
          </v-btn>
          <v-spacer></v-spacer>
        </div>

        <!-- Список потоков -->
        <div v-for="(stream, index) in streams" :key="index" class="mb-4">
          <div class="pa-4">
            <div class="d-flex align-center mb-3">
              <v-icon icon="mdi-pipe" class="mr-2" color="grey"></v-icon>
              <span class="text-subtitle-1 font-weight-medium">Поток {{ index + 1 }}</span>
            </div>
            
            <v-row>
              <v-col cols="12" md="6">
                <v-text-field
                  v-model="stream.dew_point"
                  label="Температура точки росы"
                  type="number"
                  step="0.1"
                  suffix="°C"
                  :rules="[
                    v => !!v || 'Введите значение',
                    v => (v >= -50 && v <= 50) || 'Диапазон: от -50 до 50°C'
                  ]"
                  variant="outlined"
                  density="compact"
                  hide-details="auto"
                  autocomplete="off"
                  autofill="off"
                >
                  <template v-slot:prepend-inner>
                    <v-icon icon="mdi-thermometer" size="small"></v-icon>
                  </template>
                </v-text-field>
              </v-col>
              
              <v-col cols="12" md="6">
                <v-text-field
                  v-model="stream.gas_volume"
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
                  density="compact"
                  hide-details="auto"
                  autocomplete="off"
                  autofill="off"
                >
                  <template v-slot:prepend-inner>
                    <v-icon icon="mdi-gas-cylinder" size="small"></v-icon>
                  </template>
                </v-text-field>
              </v-col>
            </v-row>
          </div>
        </div>

        <!-- Кнопка расчёта -->
        <div class="d-flex justify-center mt-6">
          <v-btn
            color="primary"
            @click="calculateMixture"
            :loading="loading"
            :disabled="loading || streams.length < 2"
            size="large"
            prepend-icon="mdi-calculator"
          >
            Рассчитать смесь
          </v-btn>
        </div>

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

const streams = ref([
  { dew_point: '', gas_volume: '' },
  { dew_point: '', gas_volume: '' }
])
const loading = ref(false)
const error = ref('')

function addStream() {
  if (streams.value.length < 10) {
    streams.value.push({ dew_point: '', gas_volume: '' })
  }
}

function removeStream() {
  if (streams.value.length > 2) {
    streams.value.pop()
  }
}

async function calculateMixture() {
  const validStreams = []
  for (const stream of streams.value) {
    const dewPoint = parseFloat(stream.dew_point)
    const volume = parseFloat(stream.gas_volume)
    
    if (isNaN(dewPoint) || isNaN(volume)) {
      error.value = 'Заполните все поля потоков'
      return
    }
    
    if (dewPoint < -50 || dewPoint > 50) {
      error.value = `ТТР потока ${streams.value.indexOf(stream) + 1} вне диапазона`
      return
    }
    
    if (volume <= 0 || volume > 1000000) {
      error.value = `Объём потока ${streams.value.indexOf(stream) + 1} некорректен`
      return
    }
    
    validStreams.push({
      dew_point: dewPoint,
      gas_volume: volume
    })
  }

  loading.value = true
  error.value = ''

  try {
    const response = await apiService.calculateMixture({
      streams: validStreams
    })

    if (response.success) {
      // Эмитим результаты в родительский компонент
      emit('calculated', response)
    } else {
      error.value = response.error || 'Ошибка при расчёте смеси'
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
.mixture-container-wrapper {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  position: relative;
}

.mixture-container {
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
.mixture-container::-webkit-scrollbar {
  width: 6px;
}

.mixture-container::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.mixture-container::-webkit-scrollbar-thumb {
  background: #888;
  border-radius: 3px;
}

.mixture-container::-webkit-scrollbar-thumb:hover {
  background: #555;
}
</style>