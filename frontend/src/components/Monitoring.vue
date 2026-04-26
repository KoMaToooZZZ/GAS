<template>
  <v-card style="height: 100%;">
    <v-card-text class="pa-2 d-flex flex-column" style="height: 100%; min-height: 0;">
      <!-- Блок фильтров -->
      <div class="flex-shrink-0 mb-2" style="margin-top: 20px;">
        <!-- MonitoringChartControls с тремя кнопками -->
        <MonitoringChartControls
          :loading="loading"
          :active-button="activeView"
          @chart="handleSwitchToChart"
          @table="handleSwitchToTable"
          @report="handleSwitchToReport"
        />
      </div>

      <!-- Основной контент -->
      <div class="main-content flex-grow-1 d-flex" style="min-height: 0;">
        <v-row class="flex-grow-1 ma-0" style="min-height: 0;">
          <!-- Левая колонка - ТОЧКИ -->
          <v-col cols="12" md="3" class="d-flex flex-column pa-0 pr-md-2" style="min-height: 0;">
            <!-- ControlPanel -->
            <MonitoringControlPanel
              :start-date="startDate"
              :end-date="endDate"
              :loading="loading"
              :data-loaded="dataLoaded"
              :selected-points-count="selectedPointIds.length"
              :filters-changed="filtersChanged"
              @update:start-date="startDate = $event"
              @update:end-date="endDate = $event"
              @load-data="loadData"
              @reset-filters="resetFilters"
            />

            <!-- Контейнер точек -->
            <div class="points-wrapper flex-grow-1 d-flex flex-column mt-2" style="min-height: 0;">
              <PointSelector
                v-model="selectedPointIds"
                class="flex-grow-1"
              />
            </div>
          </v-col>

          <!-- Правая колонка - ГРАФИК/ТАБЛИЦА/REALTIME -->
          <v-col cols="12" md="9" class="d-flex flex-column pa-0 pl-md-2" style="min-height: 0;">
            <!-- Контейнер контента -->
            <div class="chart-wrapper flex-grow-1 d-flex flex-column" style="min-height: 0;">
              <v-card variant="outlined" class="flex-grow-1 d-flex flex-column" style="min-height: 0;">
                <v-card-text class="flex-grow-1 d-flex flex-column pa-0" style="min-height: 0;">
                  <!-- Обычный график -->
                  <MoistureChart
                    v-if="activeView === 'chart'"
                    :data="chartData"
                    :loading="loading"
                    :error="error"
                    :start-date="startDate"
                    :end-date="endDate"
                    :filters-changed="filtersChanged"
                    class="flex-grow-1"
                  />
                  
                  <!-- Режим реального времени -->
                  <RealtimeChart
                    v-else-if="activeView === 'report'"
                    :selected-points="selectedPointIds"
                    :is-active="activeView === 'report'"
                    class="flex-grow-1"
                  />
                  
                  <!-- Таблица -->
                  <DataTable
                    v-else-if="activeView === 'table'"
                    :data="tableData"
                    :error="error"
                    :start-date="startDate"
                    :end-date="endDate"
                    :filters-changed="filtersChanged"
                    class="flex-grow-1"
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
import { ref, onMounted, watch } from 'vue'
import { apiService } from '@/services/api'
import { getPointInfo, loadPointsFromDB } from '@/services/points.service'
import PointSelector from './PointSelector.vue'
import MonitoringChartControls from './MonitoringChartControls.vue'
import MoistureChart from './MoistureChart.vue'
import RealtimeChart from './RealtimeChart.vue'
import DataTable from './DataTable.vue'
import MonitoringControlPanel from './MonitoringControlPanel.vue'

const loading = ref(false)
const error = ref('')
const chartData = ref([])
const tableData = ref([])
const activeView = ref('chart')
const selectedPointIds = ref([])
const startDate = ref('')
const endDate = ref('')
const pointsLoaded = ref(false)
const dataLoaded = ref(false)
const filtersChanged = ref(false)

// Фильтры на момент последней загрузки данных
const filtersAtLastLoad = ref({
  startDate: '',
  endDate: '',
  selectedPointIds: []
})

// Флаг для отслеживания предыдущего режима
const previousView = ref('chart')

// ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

function addSecondsToDateTime(dateTimeStr) {
  if (!dateTimeStr) return ''
  
  if (dateTimeStr.includes(':') && dateTimeStr.split(':').length === 3) {
    return dateTimeStr
  }
  
  if (dateTimeStr.includes('T')) {
    return dateTimeStr + ':00'
  }
  
  return dateTimeStr + 'T00:00:00'
}

function arraysEqual(a, b) {
  if (a === b) return true
  if (a.length !== b.length) return false
  
  const setA = new Set(a)
  const setB = new Set(b)
  
  if (setA.size !== setB.size) return false
  
  for (const val of setA) {
    if (!setB.has(val)) return false
  }
  
  return true
}

function compareFilters(current, last) {
  return (
    current.startDate === last.startDate &&
    current.endDate === last.endDate &&
    arraysEqual(current.selectedPointIds, last.selectedPointIds)
  )
}

// ==================== ФУНКЦИЯ ПОЛНОЙ ОЧИСТКИ ДАННЫХ ====================

function clearAllData() {
  console.log('Полная очистка всех данных (точки, даты, графики)')
  
  // Очищаем выбранные точки
  selectedPointIds.value = []
  
  // Очищаем даты
  startDate.value = ''
  endDate.value = ''
  
  // Очищаем данные графиков
  chartData.value = []
  tableData.value = []
  
  // Сбрасываем состояния
  error.value = ''
  dataLoaded.value = false
  filtersChanged.value = false
  
  // Сбрасываем сохраненные фильтры
  filtersAtLastLoad.value = {
    startDate: '',
    endDate: '',
    selectedPointIds: []
  }
  
  console.log('Все данные очищены')
}

// ==================== ОБРАБОТЧИКИ ПЕРЕКЛЮЧЕНИЯ РЕЖИМОВ ====================

// Переключение на График
function handleSwitchToChart() {
  console.log(`Переключение режима: ${previousView.value} -> chart`)
  
  // Проверяем, нужно ли очищать данные
  if (previousView.value === 'report') {
    // Реал-тайм -> График: очищаем всё
    clearAllData()
  }
  // График -> График (не меняется) или Таблица -> График: ничего не очищаем
  
  // Устанавливаем новый режим
  activeView.value = 'chart'
  previousView.value = 'chart'
}

// Переключение на Таблицу
function handleSwitchToTable() {
  console.log(`Переключение режима: ${previousView.value} -> table`)
  
  // Проверяем, нужно ли очищать данные
  if (previousView.value === 'report') {
    // Реал-тайм -> Таблица: очищаем всё
    clearAllData()
  }
  // График -> Таблица или Таблица -> Таблица: ничего не очищаем
  
  // Устанавливаем новый режим
  activeView.value = 'table'
  previousView.value = 'table'
}

// Переключение на Реал-тайм
function handleSwitchToReport() {
  console.log(`Переключение режима: ${previousView.value} -> report`)
  
  // Всегда очищаем данные при переходе на Реал-тайм (с любого режима)
  if (previousView.value !== 'report') {
    clearAllData()
  }
  
  // Устанавливаем новый режим
  activeView.value = 'report'
  previousView.value = 'report'
}

// ==================== ЗАГРУЗКА ДАННЫХ ====================

async function loadData() {
  if (!startDate.value || !endDate.value) {
    error.value = 'Заполните даты начала и окончания периода'
    return
  }
  
  if (selectedPointIds.value.length === 0) {
    error.value = 'Выберите хотя бы одну точку замера'
    return
  }
  
  loading.value = true
  error.value = ''
  
  // Очищаем данные перед загрузкой новых
  chartData.value = []
  tableData.value = []
  
  try {
    if (!pointsLoaded.value) {
      await loadPointsFromDB()
      pointsLoaded.value = true
    }
    
    const allData = []
    
    // Загружаем данные для всех выбранных точек
    const results = await Promise.all(
      selectedPointIds.value.map(async (pointId) => {
        const params = {
          start_time: addSecondsToDateTime(startDate.value),
          end_time: addSecondsToDateTime(endDate.value),
          aggregation: 'STEP_1H',
          point_id: pointId
        }
        
        console.log(`Загрузка данных для точки ${pointId}`)
        
        try {
          const response = await apiService.getDataWithCalculations(params)
          
          if (response.success && response.data && response.data.length > 0) {
            const pointInfo = getPointInfo(pointId)
            
            if (!pointInfo) {
              console.warn(`Информация о точке ${pointId} не найдена, пропускаем`)
              return []
            }
            
            const pointData = response.data.map(item => ({
              ...item,
              point_id: pointId,
              lpu_name: pointInfo.lpu_name,
              gis_name: pointInfo.gis_name,
              point_name: pointInfo.point_name,
              lpu_name_cyrillic: pointInfo.lpu_name_cyrillic || pointInfo.lpu_name,
              gis_name_cyrillic: pointInfo.gis_name_cyrillic || pointInfo.gis_name,
              point_name_cyrillic: pointInfo.point_name_cyrillic || pointInfo.point_name
            }))
            
            return pointData
          } else {
            console.warn(`Нет данных для точки ${pointId}:`, response)
            return []
          }
        } catch (err) {
          console.error(`Ошибка загрузки для точки ${pointId}:`, err)
          return []
        }
      })
    )
    
    results.forEach(pointData => {
      allData.push(...pointData)
    })
    
    if (allData.length > 0) {
      const sortedData = allData.sort((a, b) => 
        new Date(a.time).getTime() - new Date(b.time).getTime()
      )
      
      chartData.value = sortedData
      tableData.value = sortedData
      dataLoaded.value = true
      filtersChanged.value = false
      
      // Запоминаем фильтры на момент загрузки
      filtersAtLastLoad.value = {
        startDate: startDate.value,
        endDate: endDate.value,
        selectedPointIds: [...selectedPointIds.value]
      }
      
      console.log(`Загружено ${allData.length} записей для ${selectedPointIds.value.length} точек`)
      
    } else {
      chartData.value = []
      tableData.value = []
      dataLoaded.value = false
      filtersChanged.value = false
      error.value = 'Нет данных за указанный период для выбранных точек'
    }
  } catch (err) {
    error.value = err.message || 'Ошибка загрузки данных'
    dataLoaded.value = false
    filtersChanged.value = false
    console.error('Ошибка загрузки:', err)
  } finally {
    loading.value = false
  }
}

// ==================== СБРОС ФИЛЬТРОВ ====================

function resetFilters() {
  startDate.value = ''
  endDate.value = ''
  selectedPointIds.value = []
  chartData.value = []
  tableData.value = []
  error.value = ''
  dataLoaded.value = false
  filtersChanged.value = false
  activeView.value = 'chart'
  previousView.value = 'chart'
  filtersAtLastLoad.value = {
    startDate: '',
    endDate: '',
    selectedPointIds: []
  }
  console.log('Все фильтры и формы сброшены')
}

// ==================== ОТСЛЕЖИВАНИЕ ИЗМЕНЕНИЙ ФИЛЬТРОВ ====================

watch([startDate, endDate, selectedPointIds], () => {
  if (!dataLoaded.value) {
    filtersChanged.value = false
    return
  }
  
  const filtersAreSame = compareFilters(
    {
      startDate: startDate.value,
      endDate: endDate.value,
      selectedPointIds: [...selectedPointIds.value]
    },
    filtersAtLastLoad.value
  )
  
  filtersChanged.value = !filtersAreSame
}, { deep: true })

// ==================== ЖИЗНЕННЫЙ ЦИКЛ ====================

onMounted(async () => {
  console.log('Компонент Monitoring смонтирован')
  
  try {
    const connected = await apiService.checkConnection()
    if (!connected) {
      error.value = 'Нет подключения к серверу API. Убедитесь, что бэкенд запущен на localhost:8000'
      console.error('API недоступен')
      return
    }
    
    console.log('API доступен')
    
    await loadPointsFromDB()
    pointsLoaded.value = true
    console.log('Точки загружены при монтировании')
    
  } catch (err) {
    console.error('Ошибка проверки подключения:', err)
    error.value = 'Ошибка подключения к серверу'
  }
})
</script>

<style scoped>
/* ОСНОВНОЙ КОНТЕНТ - растягивается до конца */
.main-content {
  flex: 1;
  min-height: 0;
}

/* КОНТЕЙНЕРЫ ТОЧЕК И ГРАФИКА - растягиваются до конца */
.points-wrapper,
.chart-wrapper {
  flex: 1;
  min-height: 0;
}

/* Для Vuetify колонок убираем лишние отступы */
:deep(.v-col) {
  min-height: 0;
}
</style>