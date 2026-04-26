<template>
  <div class="doc-report-template">
    <!-- Контейнер отчета БЕЗ заголовка -->
    <div class="report-container">
      <!-- ЗАГОЛОВОК СТРАНИЦЫ (сверху слева) -->
      <div class="page-header" v-if="hasData">
        <div class="header-content">
          <!-- Надпись "Влагосодержание за период:" и период -->
          <div class="period-title">
            <span class="title-text">Влагосодержание за период: </span>
            <span class="period-dates">{{ formatDateTime(period.startDate) }} - {{ formatDateTime(period.endDate) }}</span>
          </div>
          
          <!-- Нумерация страниц "Страница X из Y" - СКВОЗНАЯ -->
          <div class="page-number">
            Страница {{ props.currentPage }} из {{ props.totalPages }}
          </div>
        </div>
      </div>
      
      <!-- Таблица отчета -->
      <table class="report-table">
        <!-- Шапка таблицы -->
        <thead>
          <tr>
            <!-- ФИКСИРОВАННЫЕ КОЛОНКИ -->
            <th rowspan="2" class="datetime-col">Дата/Время</th>
            <th rowspan="2" class="total-col">
              <div>Итого</div>
              <div>Масса воды (кг)</div>
            </th>
            
            <!-- ТОЧКИ ТЕКУЩЕЙ ГРУППЫ (1 или 2 точки) -->
            <th 
              v-for="point in currentGroupPoints" 
              :key="point.point_id" 
              colspan="4" 
              class="point-header"
            >
              {{ getPointDisplayName(point) }}
            </th>
          </tr>
          
          <!-- ВТОРАЯ СТРОКА ЗАГОЛОВКА -->
          <tr>
            <!-- Подзаголовки для точек текущей группы -->
            <template v-for="point in currentGroupPoints" :key="'sub-' + point.point_id">
              <th class="sub-header">ТТР (°C)</th>
              <th class="sub-header">Влага (мг/м³)</th>
              <th class="sub-header">Объем (м³)</th>
              <th class="sub-header">Масса воды (кг)</th>
            </template>
          </tr>
        </thead>
        
        <!-- ТЕЛО ТАБЛИЦЫ -->
        <tbody>
          <!-- Строки данных для текущей страницы -->
          <tr v-for="row in currentPageData" :key="row.time">
            <!-- ФИКСИРОВАННЫЕ КОЛОНКИ -->
            <td class="datetime-col">{{ formatDateTime(row.time) }}</td>
            <td class="total-col text-bold">{{ formatWaterMass(row.total_water_mass) }}</td>
            
            <!-- ДАННЫЕ ТОЧЕК ТЕКУЩЕЙ ГРУППЫ -->
            <template v-for="point in currentGroupPoints" :key="'data-' + point.point_id">
              <td>{{ formatDewPoint(row.points[point.point_id]?.dew_point) }}</td>
              <td>{{ formatMoisture(row.points[point.point_id]?.moisture_content) }}</td>
              <td>{{ formatVolume(row.points[point.point_id]?.gas_flow) }}</td>
              <td>{{ formatWaterMass(row.points[point.point_id]?.water_mass) }}</td>
            </template>
          </tr>
          
          <!-- СТРОКА ИТОГОВ (ОБЩИХ ЗА ВЕСЬ ПЕРИОД) - НА КАЖДОЙ СТРАНИЦЕ -->
          <tr class="totals-row" v-if="hasTotals">
            <td class="datetime-col text-bold">Итого за период</td>
            <td class="total-col text-bold">{{ formatWaterMass(totalTotals.total_water_mass) }}</td>
            
            <!-- ИТОГИ ДЛЯ ТОЧЕК ТЕКУЩЕЙ ГРУППЫ -->
            <template v-for="point in currentGroupPoints" :key="'total-' + point.point_id">
              <td>-</td> <!-- ТТР не суммируется -->
              <td>-</td> <!-- Влага не суммируется -->
              <td class="text-bold">{{ formatVolume(totalTotals.points[point.point_id]?.gas_flow) }}</td>
              <td class="text-bold">{{ formatWaterMass(totalTotals.points[point.point_id]?.water_mass) }}</td>
            </template>
          </tr>
          
          <!-- Сообщение если нет данных -->
          <tr v-if="currentPageData.length === 0">
            <td :colspan="2 + (currentGroupPoints.length * 4)" class="text-center py-8">
              <v-icon icon="mdi-database-off" size="48" class="mb-3 text-grey-lighten-1"></v-icon>
              <div class="text-h6 text-grey">Нет данных для отображения</div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { formatNumber, formatDateTime } from '@/services/formatting.service'

const props = defineProps({
  data: {
    type: Array,
    default: () => []
  },
  points: {
    type: Array,
    default: () => []
  },
  period: {
    type: Object,
    default: () => ({ startDate: '', endDate: '' })
  },
  title: {
    type: String,
    default: 'Отчет по влажности газа (DOC)'
  },
  format: {
    type: String,
    default: 'doc'
  },
  currentPage: {
    type: Number,
    default: 1
  },
  totalPages: {
    type: Number,
    default: 1
  }
})

// Константы - 13 строк данных на страницу + 1 строка Итого = 14 строк
const ROWS_PER_PAGE = 13
const POINTS_PER_GROUP = 2

// Реактивные данные
const transformedData = ref([])
const totalTotals = ref({ total_water_mass: 0, points: {} })
const currentGroupIndex = ref(0)

// Вычисляемые свойства

// Проверяем есть ли данные для отображения
const hasData = computed(() => {
  return props.data && props.data.length > 0
})

// Проверяем есть ли итоги для отображения
const hasTotals = computed(() => {
  return Object.keys(totalTotals.value.points).length > 0
})

// Группы точек (по 1 или 2 точки в группе)
const pointGroups = computed(() => {
  const groups = []
  const points = [...props.points]
  
  for (let i = 0; i < points.length; i += POINTS_PER_GROUP) {
    groups.push(points.slice(i, i + POINTS_PER_GROUP))
  }
  
  return groups
})

// Текущая группа точек (1 или 2 точки)
const currentGroupPoints = computed(() => {
  return pointGroups.value[currentGroupIndex.value] || []
})

// ОБЩЕЕ КОЛИЧЕСТВО СТРАНИЦ В ТЕКУЩЕЙ ГРУППЕ (для внутренних расчетов)
const pagesInCurrentGroup = computed(() => {
  if (transformedData.value.length === 0) return 1
  return Math.ceil(transformedData.value.length / ROWS_PER_PAGE)
})

// Данные для текущей страницы (13 строк данных)
const currentPageData = computed(() => {
  if (transformedData.value.length === 0) return []
  
  // Вычисляем страницу ВНУТРИ текущей группы
  const pageInGroup = getPageInCurrentGroup()
  const startRow = (pageInGroup - 1) * ROWS_PER_PAGE
  const endRow = startRow + ROWS_PER_PAGE
  
  return transformedData.value.slice(startRow, endRow)
})

// Функции форматирования
function formatDewPoint(value) {
  if (value === null || value === undefined || isNaN(value)) return '-'
  return formatNumber(value, 1)
}

function formatMoisture(value) {
  if (value === null || value === undefined || isNaN(value) || value === 0) return '-'
  return formatNumber(value, 3)
}

function formatVolume(value) {
  if (value === null || value === undefined || isNaN(value) || value === 0) return '-'
  return formatNumber(value, 0)
}

function formatWaterMass(value) {
  if (value === null || value === undefined || isNaN(value) || value === 0) return '-'
  return formatNumber(value, 3)
}

// ПОЛУЧЕНИЕ ТЕКУЩЕЙ СТРАНИЦЫ ВНУТРИ ГРУППЫ
function getPageInCurrentGroup() {
  if (props.totalPages <= 1 || pagesInCurrentGroup.value <= 1) return 1
  
  // Вычисляем накопленные страницы в предыдущих группах
  let accumulatedPages = 0
  for (let i = 0; i < currentGroupIndex.value; i++) {
    // У всех групп одинаковое количество страниц
    accumulatedPages += pagesInCurrentGroup.value
  }
  
  // Текущая страница в группе = общая текущая страница - накопленные страницы
  const pageInGroup = props.currentPage - accumulatedPages
  
  // Ограничиваем диапазоном
  return Math.max(1, Math.min(pageInGroup, pagesInCurrentGroup.value))
}

// ПРЕОБРАЗОВАНИЕ ДАННЫХ
function transformData() {
  if (!props.data || props.data.length === 0) {
    transformedData.value = []
    calculateTotals()
    return
  }
  
  // 1. Создаем массив всех уникальных времен
  const allTimes = [...new Set(props.data.map(item => item.time))].sort((a, b) => 
    new Date(a).getTime() - new Date(b).getTime()
  )
  
  // 2. Создаем мап для всех точек с null значениями по умолчанию
  const allPointsTemplate = {}
  props.points.forEach(point => {
    allPointsTemplate[point.point_id] = null
  })
  
  // 3. Создаем временную мапу с заполненным шаблоном
  const timeMap = new Map()
  
  allTimes.forEach(time => {
    timeMap.set(time, {
      time: time,
      total_water_mass: 0,
      points: { ...allPointsTemplate }
    })
  })
  
  // 4. Заполняем реальными данными
  props.data.forEach(item => {
    if (!item.time) return
    
    const row = timeMap.get(item.time)
    if (row) {
      const pointData = {
        dew_point: item.dew_point,
        moisture_content: item.moisture_content,
        gas_flow: item.gas_flow,
        water_mass: item.water_mass
      }
      
      row.points[item.point_id] = pointData
      
      if (item.water_mass !== null && item.water_mass !== undefined) {
        row.total_water_mass += item.water_mass
      }
    }
  })
  
  // 5. Преобразуем в массив
  transformedData.value = Array.from(timeMap.values())
  
  // 6. Рассчитываем итоги
  calculateTotals()
}

// Расчет итогов
function calculateTotals() {
  const totals = {
    total_water_mass: 0,
    points: {}
  }
  
  // Инициализация для каждой точки
  props.points.forEach(point => {
    totals.points[point.point_id] = {
      gas_flow: 0,
      water_mass: 0
    }
  })
  
  // Суммирование
  transformedData.value.forEach(row => {
    if (row.total_water_mass !== null && row.total_water_mass !== undefined) {
      totals.total_water_mass += row.total_water_mass
    }
    
    Object.entries(row.points || {}).forEach(([pointId, pointData]) => {
      if (pointData === null) return // Пропускаем null значения
      
      if (!totals.points[pointId]) {
        totals.points[pointId] = {
          gas_flow: 0,
          water_mass: 0
        }
      }
      
      // Суммируем только если есть значения
      if (pointData.gas_flow !== null && pointData.gas_flow !== undefined) {
        totals.points[pointId].gas_flow += pointData.gas_flow
      }
      
      if (pointData.water_mass !== null && pointData.water_mass !== undefined) {
        totals.points[pointId].water_mass += pointData.water_mass
      }
    })
  })
  
  totalTotals.value = totals
}

// Получение отображаемого имени точки
function getPointDisplayName(point) {
  return point.point_name_cyrillic || point.point_name || `Точка ${point.point_id}`
}

// ОПРЕДЕЛЕНИЕ ТЕКУЩЕЙ ГРУППЫ НА ОСНОВЕ ТЕКУЩЕЙ СТРАНИЦЫ
function updateCurrentGroup() {
  if (pointGroups.value.length === 0 || props.totalPages <= 1) {
    currentGroupIndex.value = 0
    return
  }
  
  // Вычисляем, в какой группе находится текущая страница
  let accumulatedPages = 0
  let groupIndex = 0
  
  for (let i = 0; i < pointGroups.value.length; i++) {
    // У всех групп одинаковое количество страниц (pagesInCurrentGroup.value)
    const pagesInGroup = pagesInCurrentGroup.value
    
    if (props.currentPage <= accumulatedPages + pagesInGroup) {
      groupIndex = i
      break
    }
    accumulatedPages += pagesInGroup
  }
  
  currentGroupIndex.value = Math.min(groupIndex, pointGroups.value.length - 1)
}

// Инициализация
onMounted(() => {
  nextTick(() => {
    transformData()
    updateCurrentGroup()
  })
})

// Отслеживание изменений данных
watch(() => props.data, () => {
  nextTick(() => {
    transformData()
    updateCurrentGroup()
  })
}, { deep: true })

watch(() => props.points, () => {
  nextTick(() => {
    transformData()
    updateCurrentGroup()
  })
}, { deep: true })

// При изменении текущей страницы обновляем группу
watch(() => props.currentPage, () => {
  nextTick(() => {
    updateCurrentGroup()
  })
})

// При изменении totalPages тоже обновляем
watch(() => props.totalPages, () => {
  nextTick(() => {
    updateCurrentGroup()
  })
})
</script>

<style scoped>
.doc-report-template {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.report-container {
  flex: 1;
  border: 1px solid #d0d0d0;
  border-radius: 4px;
  padding: 20px;
  background-color: white;
  display: flex;
  flex-direction: column;
  min-height: 0;
  position: relative;
}

/* ЗАГОЛОВОК СТРАНИЦЫ */
.page-header {
  margin-bottom: 10px; /* УМЕНЬШИЛ НАПОЛОВИНУ: было 20px, стало 10px */
  padding-bottom: 10px;
  border-bottom: 1px solid #d0d0d0;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.period-title {
  font-size: 1rem;
  font-weight: 500;
  color: #333;
}

.period-title .title-text {
  font-weight: 600;
  color: #1976d2;
}

.period-title .period-dates {
  font-weight: 500;
  color: #555;
}

.page-number {
  font-size: 0.9rem;
  font-weight: 500;
  color: #666;
  background-color: #f5f5f5;
  padding: 4px 10px;
  border-radius: 4px;
  border: 1px solid #ddd;
}

.report-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  height: auto;
  flex: 0 0 auto;
}

/* ВСЕ СТРОКИ ПО 36px */
.report-table thead th {
  height: 36px !important;
  min-height: 36px !important;
  max-height: 36px !important;
  line-height: 1.1;
  vertical-align: middle;
  font-size: 0.9rem;
}

.report-table tbody tr {
  height: 36px !important;
  min-height: 36px !important;
  max-height: 36px !important;
  line-height: 1.1;
  vertical-align: middle;
  font-size: 0.9rem;
}

.report-table .totals-row {
  height: 36px !important;
  min-height: 36px !important;
  max-height: 36px !important;
  line-height: 1.1;
  vertical-align: middle;
  font-size: 0.9rem;
}

.report-table th {
  border: 1px solid #000;
  padding: 4px 8px;
  background-color: #f2f2f2;
  font-weight: bold;
  text-align: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  box-sizing: border-box;
}

.report-table td {
  border: 1px solid #d0d0d0;
  padding: 4px 8px;
  text-align: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: middle;
  box-sizing: border-box;
}

.datetime-col {
  width: 140px;
  min-width: 140px;
  max-width: 140px;
}

.total-col {
  width: 133px;
  min-width: 133px;
  max-width: 133px;
}

.point-header {
  background-color: #e6f2ff !important;
}

.sub-header {
  font-weight: normal !important;
  font-size: 0.85rem;
}

.totals-row td {
  background-color: #fff2cc;
  border-top: 2px solid #000 !important;
  font-weight: bold;
}

.text-bold {
  font-weight: bold;
}

/* Стилизация для Word-отчета */
.report-table tr:nth-child(even) {
  background-color: #f9f9f9;
}

/* Отключаем hover эффект */
.report-table tr:hover {
  background-color: inherit !important;
}

/* Сообщение о пустых данных */
.report-table .text-center {
  vertical-align: middle;
}
</style>