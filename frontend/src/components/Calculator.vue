<template>
  <v-card style="height: 100%;">
    <v-card-text class="pa-2 d-flex flex-column" style="height: 100%; min-height: 0;">
      <!-- БЛОК КНОПОК -->
      <div class="flex-shrink-0 mb-2" style="margin-top: 20px;">
        <CalculatorChartControls
          :active-button="activeCalculator"
          @moisture="handleMoistureClick"
          @mixture="handleMixtureClick"
        />
      </div>

      <!-- ОСНОВНОЙ КОНТЕНТ -->
      <div class="main-content flex-grow-1 d-flex" style="min-height: 0;">
        <v-row class="flex-grow-1 ma-0" style="min-height: 0;">
          <!-- Левая колонка (3/12) - РЕЗУЛЬТАТЫ -->
          <v-col cols="12" md="3" class="d-flex flex-column pa-0 pr-md-2" style="min-height: 0;">
            <!-- Контейнер результатов -->
            <div class="flex-grow-1 d-flex flex-column" style="min-height: 0;">
              <v-card variant="outlined" class="flex-grow-1 d-flex flex-column" style="min-height: 0;">
                <v-card-text class="flex-grow-1 d-flex flex-column justify-center pa-4" style="overflow-y: auto;">
                  <!-- Если есть результаты - показываем их (ВСЁ ЦЕНТРИРОВАНО) -->
                  <div v-if="calculationResult" class="calculation-results text-center">
                    <div class="mb-4">
                      <v-icon 
                        :icon="activeCalculator === 'moisture' ? 'mdi-water' : 'mdi-mix'" 
                        size="48" 
                        :color="activeCalculator === 'moisture' ? 'blue' : 'green'"
                      ></v-icon>
                      <div class="text-h5 font-weight-bold mt-2">
                        {{ activeCalculator === 'moisture' ? 'Влагосодержание' : 'Параметры смеси' }}
                      </div>
                    </div>
                    
                    <!-- Для калькулятора влаги -->
                    <div v-if="activeCalculator === 'moisture' && calculationResult" class="text-center">
                      <div class="mb-4">
                        <div class="d-flex align-center justify-center mb-2">
                          <v-icon icon="mdi-water-percent" class="mr-2" color="blue"></v-icon>
                          <span class="text-h6 font-weight-bold">Влагосодержание</span>
                        </div>
                        <div class="text-h3 text-blue font-weight-bold">
                          {{ calculationResult.moisture_content }}
                          <span class="text-h6 text-grey"> мг/м³</span>
                        </div>
                      </div>
                      
                      <div>
                        <div class="d-flex align-center justify-center mb-2">
                          <v-icon icon="mdi-weight" class="mr-2" color="green"></v-icon>
                          <span class="text-h6 font-weight-bold">Масса воды</span>
                        </div>
                        <div class="text-h3 text-green font-weight-bold">
                          {{ calculationResult.water_volume }}
                          <span class="text-h6 text-grey"> кг</span>
                        </div>
                      </div>
                    </div>
                    
                    <!-- Для калькулятора смеси -->
                    <div v-if="activeCalculator === 'mixture' && calculationResult" class="text-center">
                      <div class="mb-4">
                        <div class="d-flex align-center justify-center mb-2">
                          <v-icon icon="mdi-chart-pie" class="mr-2" color="blue"></v-icon>
                          <span class="text-h6 font-weight-bold">Общий объём</span>
                        </div>
                        <div class="text-h3 text-blue font-weight-bold">
                          {{ calculationResult.total_volume }}
                          <span class="text-h6 text-grey"> м³</span>
                        </div>
                      </div>
                      
                      <div class="mb-4">
                        <div class="d-flex align-center justify-center mb-2">
                          <v-icon icon="mdi-water-percent" class="mr-2" color="green"></v-icon>
                          <span class="text-h6 font-weight-bold">Влажность смеси</span>
                        </div>
                        <div class="text-h3 text-green font-weight-bold">
                          {{ calculationResult.mixture_moisture_content }}
                          <span class="text-h6 text-grey"> мг/м³</span>
                        </div>
                      </div>
                      
                      <div>
                        <div class="d-flex align-center justify-center mb-2">
                          <v-icon icon="mdi-weight" class="mr-2" color="orange"></v-icon>
                          <span class="text-h6 font-weight-bold">Общая масса воды</span>
                        </div>
                        <div class="text-h3 text-orange font-weight-bold">
                          {{ calculationResult.total_water_mass }}
                          <span class="text-h6 text-grey"> кг</span>
                        </div>
                      </div>
                    </div>
                  </div>
                  
                  <!-- Если нет результатов - показываем информацию (ЦЕНТРИРОВАННО) -->
                  <div v-else class="text-center text-grey d-flex flex-column justify-center align-center" style="height: 100%;">
                    <v-icon icon="mdi-calculator" size="64" class="mb-4" color="primary"></v-icon>
                    <div class="text-body-1">
                      {{ activeCalculator === 'moisture' ? 
                        'Введите параметры для расчёта влагосодержания' : 
                        'Введите параметры для расчёта смеси газов' 
                      }}
                    </div>
                  </div>
                </v-card-text>
              </v-card>
            </div>
          </v-col>
          
          <!-- Правая колонка (9/12) - КАЛЬКУЛЯТОР -->
          <v-col cols="12" md="9" class="d-flex flex-column pa-0 pl-md-2" style="min-height: 0;">
            <!-- Контейнер калькулятора -->
            <div class="chart-wrapper flex-grow-1 d-flex flex-column" style="min-height: 0;">
              <v-card variant="outlined" class="flex-grow-1 d-flex flex-column" style="min-height: 0;">
                <v-card-text class="flex-grow-1 d-flex flex-column pa-0" style="min-height: 0; overflow-y: auto;">
                  <MoistureCalculator 
                    v-if="activeCalculator === 'moisture'" 
                    @calculated="handleMoistureCalculated"
                  />
                  <MixtureCalculator 
                    v-else 
                    @calculated="handleMixtureCalculated"
                  />
                </v-card-text>
              </v-card>
            </div>
          </v-col>
        </v-row>
      </div>
    </v-card-text>
  </v-card>
</template>

<script setup>
import { ref } from 'vue'
import MoistureCalculator from '@/components/MoistureCalculator.vue'
import MixtureCalculator from '@/components/MixtureCalculator.vue'
import CalculatorChartControls from '@/components/CalculatorChartControls.vue'

const activeCalculator = ref('moisture')
const calculationResult = ref(null)

function handleMoistureClick() {
  activeCalculator.value = 'moisture'
  calculationResult.value = null // Очищаем результаты при переключении
}

function handleMixtureClick() {
  activeCalculator.value = 'mixture'
  calculationResult.value = null // Очищаем результаты при переключении
}

function handleMoistureCalculated(result) {
  calculationResult.value = result
}

function handleMixtureCalculated(result) {
  calculationResult.value = result
}
</script>

<style scoped>
.main-content {
  flex: 1;
  min-height: 0;
}

.chart-wrapper {
  flex: 1;
  min-height: 0;
}

:deep(.v-col) {
  min-height: 0;
}

/* Стили для результатов - всё по центру */
.calculation-results {
  height: 100%;
}

/* Центрируем все дочерние элементы */
.calculation-results > * {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

/* Стили скролла */
:deep(.v-card-text::-webkit-scrollbar) {
  width: 6px;
}

:deep(.v-card-text::-webkit-scrollbar-track) {
  background: #f1f1f1;
  border-radius: 3px;
}

:deep(.v-card-text::-webkit-scrollbar-thumb) {
  background: #888;
  border-radius: 3px;
}

:deep(.v-card-text::-webkit-scrollbar-thumb:hover) {
  background: #555;
}
</style>