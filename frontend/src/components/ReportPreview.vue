<template>
  <div class="report-preview-container fill-height">
    <v-card variant="outlined" class="fill-height d-flex flex-column">
      <!-- Заголовок с пагинацией -->
      <v-card-title class="d-flex align-center justify-space-between flex-wrap flex-shrink-0">
        <!-- ЛЕВЫЙ УГОЛ: Индикатор изменения фильтров -->
        <div v-if="filtersChanged" class="filters-changed-indicator">
          <span class="filters-changed-text">Фильтры изменены!</span>
        </div>
        
        <!-- ЦЕНТР: Пагинация (для DOC, PDF, XLSX) -->
        <div v-if="reportGenerated && (reportFormat === 'doc' || reportFormat === 'pdf' || reportFormat === 'xlsx') && totalPages > 1" 
             class="pagination-controls d-flex align-center justify-center">
          <v-btn 
            icon="mdi-chevron-left" 
            variant="text" 
            size="large"
            :disabled="currentPage === 1"
            @click="goToPage(currentPage - 1)"
          ></v-btn>
          <span class="mx-2 text-h6 font-weight-medium">{{ currentPage }} / {{ totalPages }}</span>
          <v-btn 
            icon="mdi-chevron-right" 
            variant="text" 
            size="large"
            :disabled="currentPage === totalPages"
            @click="goToPage(currentPage + 1)"
          ></v-btn>
        </div>
        
        <!-- ПРАВЫЙ УГОЛ: Количество записей -->
        <v-chip v-if="reportGenerated" color="primary" variant="flat" size="small">
          <v-icon icon="mdi-database" size="small" class="mr-1"></v-icon>
          {{ recordsCount }} записей
        </v-chip>
      </v-card-title>

      <!-- Область предпросмотра -->
      <v-card-text class="flex-grow-1 pa-0" style="min-height: 0; overflow: auto;">
        <!-- XLSX отчет -->
        <XlsxReportTemplate
          v-if="reportGenerated && reportFormat === 'xlsx'"
          :data="data"
          :points="points"
          :period="period"
          :title="reportTitle"
          :format="reportFormat"
          :current-page="currentPage"
          :total-pages="totalPages"
        />
        
        <!-- PDF отчет -->
        <PdfReportTemplate
          v-else-if="reportGenerated && reportFormat === 'pdf'"
          :data="data"
          :points="points"
          :period="period"
          :title="reportTitle"
          :format="reportFormat"
          :current-page="currentPage"
          :total-pages="totalPages"
        />
        
        <!-- DOC шаблон -->
        <DocReportTemplate
          v-else-if="reportGenerated && reportFormat === 'doc'"
          :data="data"
          :points="points"
          :period="period"
          :title="reportTitle"
          :format="reportFormat"
          :current-page="currentPage"
          :total-pages="totalPages"
        />
        
        <!-- Когда отчет не сгенерирован -->
        <div v-else class="fill-height d-flex align-center justify-center pa-8">
          <div class="text-center">
            <v-icon icon="mdi-file-chart-outline" size="64" class="mb-3 text-grey-lighten-1"></v-icon>
            <div class="text-h6 text-grey">Предпросмотр отчета</div>
            <div class="text-caption text-grey mt-2">Выберите точки, период и нажмите "Предпросмотр"</div>
          </div>
        </div>
      </v-card-text>
    </v-card>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { formatDateTime } from '@/services/formatting.service'
import XlsxReportTemplate from './XlsxReportTemplate.vue'
import PdfReportTemplate from './PdfReportTemplate.vue'
import DocReportTemplate from './DocReportTemplate.vue'

const props = defineProps({
  reportGenerated: {
    type: Boolean,
    default: false
  },
  period: {
    type: Object,
    default: () => ({ startDate: '', endDate: '' })
  },
  pointsCount: {
    type: Number,
    default: 0
  },
  filtersChanged: {
    type: Boolean,
    default: false
  },
  data: {
    type: Array,
    default: () => []
  },
  points: {
    type: Array,
    default: () => []
  },
  reportFormat: {
    type: String,
    default: 'xlsx'
  }
})

// Локальные данные для пагинации - сохраняем состояние между переключениями
const currentPage = ref(1)
const totalPages = ref(1)

// Кэш данных для разных форматов
const lastDocData = ref(null)
const lastDocPoints = ref([])
const lastPdfData = ref(null)
const lastPdfPoints = ref([])
const lastXlsxData = ref(null)
const lastXlsxPoints = ref([])

// Заголовок отчета
const reportTitle = computed(() => {
  return `Отчет по влажности газа (${props.reportFormat.toUpperCase()})`
})

// Количество записей - как в мониторинге
const recordsCount = computed(() => {
  return props.data ? props.data.length : 0
})

// Вспомогательная функция для расчета страниц в DOC/PDF/XLSX форматах
function calculateReportPages(data, points) {
  if (!data || data.length === 0 || !points || points.length === 0) {
    return 1
  }
  
  // 1. Количество уникальных временных точек (часов)
  const uniqueTimes = [...new Set(data.map(item => item.time))].length
  
  // 2. 13 строк данных на страницу + 1 строка Итого = 14 строк на страницу
  const ROWS_PER_PAGE = 13
  const pagesPerGroup = Math.ceil(uniqueTimes / ROWS_PER_PAGE)
  
  // 3. Группы точек (по 2 точки в группе)
  const POINTS_PER_GROUP = 2
  const groups = Math.ceil(points.length / POINTS_PER_GROUP)
  
  // 4. Общее количество страниц = группы * страниц в группе
  return Math.max(1, groups * pagesPerGroup)
}

// Функция перехода на страницу
function goToPage(page) {
  if (page >= 1 && page <= totalPages.value) {
    currentPage.value = page
  }
}

// Сохраняем данные для формата
function saveDataForFormat(format, data, points) {
  if (format === 'doc') {
    lastDocData.value = data
    lastDocPoints.value = [...points]
  } else if (format === 'pdf') {
    lastPdfData.value = data
    lastPdfPoints.value = [...points]
  } else if (format === 'xlsx') {
    lastXlsxData.value = data
    lastXlsxPoints.value = [...points]
  }
}

// Получаем данные для формата
function getDataForFormat(format) {
  if (format === 'doc') {
    return { data: lastDocData.value, points: lastDocPoints.value }
  } else if (format === 'pdf') {
    return { data: lastPdfData.value, points: lastPdfPoints.value }
  } else if (format === 'xlsx') {
    return { data: lastXlsxData.value, points: lastXlsxPoints.value }
  }
  return { data: null, points: [] }
}

// Пересчитываем количество страниц на основе реальных данных
watch(() => props.data, (newData) => {
  if ((props.reportFormat === 'doc' || props.reportFormat === 'pdf' || props.reportFormat === 'xlsx') && 
      newData.length > 0 && props.points.length > 0) {
    
    // Сохраняем данные для текущего формата
    saveDataForFormat(props.reportFormat, newData, props.points)
    
    totalPages.value = calculateReportPages(newData, props.points)
    
    // Если текущая страница больше общего количества страниц - переходим на последнюю
    if (currentPage.value > totalPages.value) {
      currentPage.value = totalPages.value
    }
  } else {
    totalPages.value = 1
  }
}, { deep: true })

// При изменении формата отчета
watch(() => props.reportFormat, (newFormat, oldFormat) => {
  nextTick(() => {
    if (newFormat === 'doc' || newFormat === 'pdf' || newFormat === 'xlsx') {
      // При переключении между форматами отчетов
      let targetData, targetPoints
      
      if (props.reportGenerated && props.data.length > 0 && props.points.length > 0) {
        // Используем текущие данные из пропсов
        targetData = props.data
        targetPoints = props.points
      } else {
        // Или используем сохраненные данные для этого формата
        const saved = getDataForFormat(newFormat)
        targetData = saved.data
        targetPoints = saved.points
      }
      
      if (targetData && targetData.length > 0 && targetPoints && targetPoints.length > 0) {
        totalPages.value = calculateReportPages(targetData, targetPoints)
        
        // Если текущая страница больше общего количества страниц - переходим на последнюю
        if (currentPage.value > totalPages.value) {
          currentPage.value = totalPages.value
        }
      } else {
        totalPages.value = 1
      }
    } else {
      // При переключении на другие форматы (если будут)
      currentPage.value = 1
      totalPages.value = 1
    }
  })
}, { immediate: true })

watch(() => props.points, (newPoints) => {
  if ((props.reportFormat === 'doc' || props.reportFormat === 'pdf' || props.reportFormat === 'xlsx') && 
      props.data.length > 0 && newPoints.length > 0) {
    
    // Сохраняем точки для текущего формата
    saveDataForFormat(props.reportFormat, props.data, newPoints)
    
    totalPages.value = calculateReportPages(props.data, newPoints)
    
    // Если текущая страница больше общего количества страниц - переходим на последнюю
    if (currentPage.value > totalPages.value) {
      currentPage.value = totalPages.value
    }
  }
}, { deep: true })

// При загрузке новых данных сбрасываем на первую страницу
watch(() => props.reportGenerated, (newValue) => {
  if (newValue) {
    // При генерации нового отчета сбрасываем на первую страницу
    currentPage.value = 1
    
    // Пересчитываем страницы для форматов отчетов
    if ((props.reportFormat === 'doc' || props.reportFormat === 'pdf' || props.reportFormat === 'xlsx') && 
        props.data.length > 0 && props.points.length > 0) {
      nextTick(() => {
        totalPages.value = calculateReportPages(props.data, props.points)
      })
    }
  }
})

// Инициализация при монтировании
watch(() => props.reportFormat, () => {
  // При изменении формата инициализируем пагинацию
  if ((props.reportFormat === 'doc' || props.reportFormat === 'pdf' || props.reportFormat === 'xlsx') && 
      props.reportGenerated && props.data.length > 0 && props.points.length > 0) {
    nextTick(() => {
      totalPages.value = calculateReportPages(props.data, props.points)
    })
  }
}, { immediate: true })
</script>

<style scoped>
.report-preview-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* Расположение элементов в заголовке */
.v-card-title {
  position: relative;
  min-height: 52px;
}

/* ИНДИКАТОР ФИЛЬТРОВ - ЛЕВЫЙ УГОЛ */
.filters-changed-indicator {
  position: absolute;
  left: 16px;
  top: 50%;
  transform: translateY(-50%);
}

.filters-changed-text {
  font-size: 1rem;
  font-weight: 700;
  color: #ff0000 !important;
  padding: 2px 8px;
  border-radius: 4px;
  background-color: transparent !important;
}

/* ПАГИНАЦИЯ - ЦЕНТР */
.pagination-controls {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  flex: 0 0 auto;
}

/* КОЛИЧЕСТВО ЗАПИСЕЙ - ПРАВЫЙ УГОЛ */
.v-card-title .v-chip {
  position: absolute;
  right: 16px;
  top: 50%;
  transform: translateY(-50%);
}

/* Адаптивность для мобильных */
@media (max-width: 960px) {
  .v-card-title {
    flex-direction: column;
    align-items: stretch !important;
    min-height: auto;
    padding: 16px;
  }
  
  .filters-changed-indicator {
    position: static;
    transform: none;
    left: auto;
    top: auto;
    order: 1;
    text-align: center;
    margin-bottom: 8px;
  }
  
  .pagination-controls {
    position: static;
    transform: none;
    left: auto;
    top: auto;
    order: 2;
    margin: 8px 0;
    justify-content: center;
  }
  
  .v-card-title .v-chip {
    position: static;
    transform: none;
    right: auto;
    top: auto;
    order: 3;
    align-self: center;
    margin-top: 8px;
  }
  
  .filters-changed-text {
    font-size: 0.875rem;
  }
}

@media (max-width: 600px) {
  .filters-changed-text {
    font-size: 0.75rem;
  }
}
</style>