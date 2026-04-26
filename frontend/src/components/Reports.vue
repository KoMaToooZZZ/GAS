<template>
  <v-card style="height: 100%;">
    <v-card-text class="pa-2 d-flex flex-column" style="height: 100%; min-height: 0;">
      <div class="flex-shrink-0 mb-2" style="margin-top: 20px;">
        <ReportChartControls
          :loading="loading"
          :active-button="activeReportType"
          @xlsx="handleXlsx"
          @pdf="handlePdf"
          @doc="handleDoc"
        />
      </div>

      <div class="main-content flex-grow-1 d-flex" style="min-height: 0;">
        <v-row class="flex-grow-1 ma-0" style="min-height: 0;">
          <v-col cols="12" md="3" class="d-flex flex-column pa-0 pr-md-2" style="min-height: 0;">
            <ReportControlPanel
              :start-date="startDate"
              :end-date="endDate"
              :loading="loading"
              :data-loaded="dataLoaded"
              :selected-points-count="selectedPointIds.length"
              :filters-changed="filtersChanged"
              @update:start-date="startDate = $event"
              @update:end-date="endDate = $event"
              @preview="loadData"
              @export="exportReport"
              @reset="resetFilters"
            />

            <div class="points-wrapper flex-grow-1 d-flex flex-column mt-2" style="min-height: 0;">
              <PointSelector
                v-model="selectedPointIds"
                class="flex-grow-1"
              />
            </div>
          </v-col>

          <v-col cols="12" md="9" class="d-flex flex-column pa-0 pl-md-2" style="min-height: 0;">
            <div class="preview-wrapper flex-grow-1 d-flex flex-column" style="min-height: 0;">
              <ReportPreview
                v-if="activeReportType === 'xlsx'"
                :report-generated="dataLoaded"
                :period="previewPeriod"
                :points-count="previewPointsCount"
                :filters-changed="filtersChanged"
                :data="previewData"
                :points="previewPoints"
                :report-format="activeReportType"
              />
              
              <ReportPreview
                v-else-if="activeReportType === 'pdf'"
                :report-generated="dataLoaded"
                :period="previewPeriod"
                :points-count="previewPointsCount"
                :filters-changed="filtersChanged"
                :data="previewData"
                :points="previewPoints"
                :report-format="activeReportType"
              />
              
              <ReportPreview
                v-else
                :report-generated="dataLoaded"
                :period="previewPeriod"
                :points-count="previewPointsCount"
                :filters-changed="filtersChanged"
                :data="previewData"
                :points="previewPoints"
                :report-format="activeReportType"
              />
            </div>
          </v-col>
        </v-row>
      </div>
    </v-card-text>
  </v-card>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { apiService } from '@/services/api'
import { getPointInfo, loadPointsFromDB } from '@/services/points.service'
import PointSelector from './PointSelector.vue'
import ReportChartControls from './ReportChartControls.vue'
import ReportControlPanel from './ReportControlPanel.vue'
import ReportPreview from './ReportPreview.vue'

const loading = ref(false)
const selectedPointIds = ref([])
const startDate = ref('')
const endDate = ref('')
const dataLoaded = ref(false)
const filtersChanged = ref(false)
const activeReportType = ref('xlsx')
const pointsLoaded = ref(false)

// Данные на момент последнего предпросмотра
const rawReportData = ref([])
const previewPointsInfo = ref([])

// Фильтры на момент последнего предпросмотра - КАК В Monitoring.vue
const filtersAtLastPreview = ref({
  startDate: '',
  endDate: '',
  selectedPointIds: []
})

// Компьютед свойства для превью
const previewPeriod = computed(() => ({
  startDate: startDate.value || '',
  endDate: endDate.value || ''
}))

const previewPointsCount = computed(() => previewPointsInfo.value.length)

const previewData = computed(() => rawReportData.value)

const previewPoints = computed(() => previewPointsInfo.value)

function handleXlsx() {
  activeReportType.value = 'xlsx'
}

function handlePdf() {
  activeReportType.value = 'pdf'
}

function handleDoc() {
  activeReportType.value = 'doc'
}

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

async function loadData() {
  console.log('🔄 Загрузка данных для предпросмотра...')
  console.log('Дата начала:', startDate.value)
  console.log('Дата окончания:', endDate.value)
  console.log('Выбранные точки:', selectedPointIds.value)
  
  if (!startDate.value || !endDate.value) {
    alert('❌ Заполните даты начала и окончания периода')
    return
  }
  
  if (selectedPointIds.value.length === 0) {
    alert('❌ Выберите хотя бы одну точку замера')
    return
  }
  
  loading.value = true
  
  try {
    if (!pointsLoaded.value) {
      await loadPointsFromDB()
      pointsLoaded.value = true
    }
    
    const allData = []
    
    // ВСЕ ЗАПРОСЫ ПАРАЛЛЕЛЬНО БЕЗ ОГРАНИЧЕНИЙ
    const results = await Promise.all(
      selectedPointIds.value.map(async (pointId) => {
        const params = {
          start_time: addSecondsToDateTime(startDate.value),
          end_time: addSecondsToDateTime(endDate.value),
          aggregation: 'STEP_1H',
          point_id: pointId
        }
        
        try {
          const response = await apiService.getDataWithCalculations(params)
          
          if (response.success && response.data) {
            const pointInfo = getPointInfo(pointId)
            
            if (!pointInfo) {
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
            return []
          }
        } catch (err) {
          return []
        }
      })
    )
    
    results.forEach(pointData => {
      allData.push(...pointData)
    })
    
    // ПОЛНАЯ СИНХРОНИЗАЦИЯ С Monitoring.vue
    if (allData.length > 0) {
      const sortedData = allData.sort((a, b) => 
        new Date(a.time).getTime() - new Date(b.time).getTime()
      )
      
      rawReportData.value = sortedData
      
      // Сохраняем информацию о точках на момент предпросмотра
      previewPointsInfo.value = selectedPointIds.value.map(id => getPointInfo(id)).filter(Boolean)
      
      dataLoaded.value = true
      filtersChanged.value = false
      
      // Запоминаем фильтры на момент ЭТОГО предпросмотра - КАК В Monitoring.vue
      filtersAtLastPreview.value = {
        startDate: startDate.value,
        endDate: endDate.value,
        selectedPointIds: [...selectedPointIds.value]
      }
      
      console.log(`✅ Данные загружены: ${allData.length} записей, ${previewPointsInfo.value.length} точек`)
      
    } else {
      // ЕСЛИ НЕТ ДАННЫХ - ТОЧНО КАК В Monitoring.vue
      rawReportData.value = []
      previewPointsInfo.value = []
      dataLoaded.value = false
      filtersChanged.value = false
      alert('⚠️ Нет данных за указанный период для выбранных точек')
    }
    
  } catch (err) {
    console.error('Ошибка загрузки данных:', err)
    alert(`❌ Ошибка загрузки данных: ${err.message || 'Неизвестная ошибка'}`)
    rawReportData.value = []
    previewPointsInfo.value = []
    dataLoaded.value = false
    filtersChanged.value = false
  } finally {
    loading.value = false
  }
}

async function exportReport() {
  console.log('📤 Экспорт отчета в формате:', activeReportType.value)
  console.log('📅 Дата начала:', startDate.value)
  console.log('📅 Дата окончания:', endDate.value)
  console.log('📍 Выбранные точки:', selectedPointIds.value)
  console.log('📊 Данные загружены:', dataLoaded.value)
  console.log('🔄 Фильтры изменены:', filtersChanged.value)
  
  // Проверяем базовые условия
  if (!startDate.value || !endDate.value) {
    alert('❌ Не указан период!\n\nЗаполните даты начала и окончания периода.')
    return
  }
  
  if (selectedPointIds.value.length === 0) {
    alert('❌ Не выбраны точки замера!\n\nВыберите хотя бы одну точку в левой панели.')
    return
  }
  
  if (!dataLoaded.value) {
    alert('⚠️ Данные не загружены!\n\nСначала нажмите "Предпросмотр" чтобы загрузить данные.')
    return
  }
  
  if (filtersChanged.value) {
    alert('⚠️ Фильтры изменены!\n\nПосле изменения фильтров нужно снова нажать "Предпросмотр".')
    return
  }
  
  loading.value = true
  
  try {
    // Формируем данные для экспорта
    const exportData = {
      format: activeReportType.value,
      start_date: addSecondsToDateTime(startDate.value),  // Используем ту же функцию что и в предпросмотре
      end_date: addSecondsToDateTime(endDate.value),      // Используем ту же функцию что и в предпросмотре
      point_ids: selectedPointIds.value,
      title: `Отчет по влажности газа (${activeReportType.value.toUpperCase()})`
    }
    
    console.log('📨 Отправка запроса на экспорт:', exportData)
    
    // Отправляем запрос на бэкенд
    const response = await apiService.exportReport(exportData)
    
    console.log('✅ Ответ от сервера:', response)
    
    if (response.success && response.download_url) {
      // Создаем ссылку для скачивания
      const downloadUrl = `http://localhost:8000${response.download_url}`
      
      console.log('🔗 Ссылка для скачивания:', downloadUrl)
      
      // Открываем в новом окне для скачивания
      window.open(downloadUrl, '_blank')
      
      // Показываем информацию об отчете
      alert(`✅ Отчет успешно сгенерирован!\n\n📊 Формат: ${activeReportType.value.toUpperCase()}\n📍 Точек: ${selectedPointIds.value.length}\n📁 Размер: ${formatFileSize(response.file_size || 0)}\n\nСкачивание началось в новом окне.`)
    } else {
      throw new Error(response.message || 'Ошибка генерации отчета')
    }
    
  } catch (err) {
    console.error('❌ Ошибка экспорта:', err)
    
    // Извлекаем детальное сообщение об ошибке
    let errorMessage = ''
    
    if (err.response?.data?.detail) {
      errorMessage = err.response.data.detail
    } else if (err.response?.data?.error) {
      errorMessage = err.response.data.error
    } else if (err.message) {
      errorMessage = err.message
    } else {
      errorMessage = 'Неизвестная ошибка'
    }
    
    alert(`❌ Ошибка экспорта отчета:\n\n${errorMessage}`)
    
  } finally {
    loading.value = false
  }
}

function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return '0 Bytes'
  
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

function resetFilters() {
  console.log('🔄 Сброс фильтров')
  startDate.value = ''
  endDate.value = ''
  selectedPointIds.value = []
  rawReportData.value = []
  previewPointsInfo.value = []
  dataLoaded.value = false
  filtersChanged.value = false
  activeReportType.value = 'xlsx'
  pointsLoaded.value = false
  filtersAtLastPreview.value = {
    startDate: '',
    endDate: '',
    selectedPointIds: []
  }
}

// Функции для сравнения фильтров - КАК В Monitoring.vue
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

// Проверка возможности экспорта
const canExport = computed(() => {
  const can = dataLoaded.value && !filtersChanged.value && selectedPointIds.value.length > 0
  console.log('✅ canExport проверка:', can, {
    dataLoaded: dataLoaded.value,
    filtersChanged: filtersChanged.value,
    pointsCount: selectedPointIds.value.length
  })
  return can
})

// Оптимизированная логика отслеживания изменений фильтров - КАК В Monitoring.vue
watch([startDate, endDate, selectedPointIds], () => {
  // Быстрая проверка: если данные не загружены, фильтры не изменены
  if (!dataLoaded.value) {
    filtersChanged.value = false
    return
  }
  
  // Только если данные загружены - делаем полноценное сравнение
  const filtersAreSame = compareFilters(
    {
      startDate: startDate.value,
      endDate: endDate.value,
      selectedPointIds: [...selectedPointIds.value]
    },
    filtersAtLastPreview.value
  )
  
  filtersChanged.value = !filtersAreSame
  console.log('🔄 Проверка фильтров:', {
    changed: !filtersAreSame,
    currentStart: startDate.value,
    lastStart: filtersAtLastPreview.value.startDate,
    currentPoints: selectedPointIds.value,
    lastPoints: filtersAtLastPreview.value.selectedPointIds
  })
}, { deep: true })

onMounted(() => {
  console.log('✅ Компонент Reports загружен')
  
  // НЕ УСТАНАВЛИВАЕМ ДАТЫ АВТОМАТИЧЕСКИ!
  // Поля должны оставаться пустыми
})
</script>

<style scoped>
.main-content {
  flex: 1;
  min-height: 0;
}

.points-wrapper,
.preview-wrapper {
  flex: 1;
  min-height: 0;
}

:deep(.v-col) {
  min-height: 0;
}
</style>