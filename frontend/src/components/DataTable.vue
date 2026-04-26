<template>
  <div class="data-table-container">
    <v-card v-if="transformedData.length > 0" variant="flat" class="fill-height d-flex flex-column">
      <!-- Заголовок таблицы с периодом и пагинацией -->
      <v-card-title class="d-flex align-center flex-wrap flex-shrink-0">
        <div class="d-flex align-center">
          <v-icon icon="mdi-table" class="mr-2" color="primary"></v-icon>
          <span class="text-h6 font-weight-medium">
            Таблица данных на период: 
          </span>
        </div>
        <div class="period-dates ml-1">
          <span class="text-h6 font-weight-medium">
            {{ formatDateTime(periodFromData.startDate) }} - {{ formatDateTime(periodFromData.endDate) }}
          </span>
        </div>
        
        <div v-if="filtersChanged" class="filters-changed-indicator ml-2">
          <span class="filters-changed-text">Фильтры изменены!</span>
        </div>
        
        <v-spacer></v-spacer>
        
        <!-- ПАГИНАЦИЯ (чистый вид, без рамки и фона) -->
        <div v-if="totalPages > 1" class="pagination-controls d-flex align-center mr-2">
          <v-btn 
            icon="mdi-chevron-left" 
            variant="text" 
            size="large"
            :disabled="currentPage === 1"
            @click="currentPage--"
          ></v-btn>
          <span class="mx-2 text-h6 font-weight-medium">{{ currentPage }} / {{ totalPages }}</span>
          <v-btn 
            icon="mdi-chevron-right" 
            variant="text" 
            size="large"
            :disabled="currentPage === totalPages"
            @click="currentPage++"
          ></v-btn>
        </div>
        
        <v-chip color="primary" variant="flat" size="small">
          <v-icon icon="mdi-database" size="small" class="mr-1"></v-icon>
          {{ totalRecords }} временных точек
        </v-chip>
      </v-card-title>

      <!-- Контейнер таблицы -->
      <div class="table-wrapper">
        <div class="table-inner">
          <table class="data-table">
            <!-- ШАПКА ТАБЛИЦЫ -->
            <thead>
              <!-- ПЕРВАЯ СТРОКА ЗАГОЛОВКА -->
              <tr>
                <!-- ФИКСИРОВАННЫЕ КОЛОНКИ -->
                <th rowspan="2" class="text-left fixed-col datetime-col">Дата/Время</th>
                <th rowspan="2" class="text-center fixed-col total-col">
                <div>Итого</div>
                <div>Масса воды (кг)</div>
                </th>
                
                <!-- ТОЧКИ ТЕКУЩЕГО "ОКНА" -->
                <th 
                  v-for="point in paginatedPoints" 
                  :key="point.point_id" 
                  colspan="4" 
                  class="text-center point-header"
                >
                  {{ getDisplayPointName(point) }}
                </th>
              </tr>
              
              <!-- ВТОРАЯ СТРОКА ЗАГОЛОВКА -->
              <tr>
                <!-- Подзаголовки для точек текущего "окна" -->
                <th 
                  v-for="(subHeader, index) in getPaginatedSubHeaders()" 
                  :key="index"
                  class="text-center"
                >
                  {{ subHeader }}
                </th>
              </tr>
            </thead>
            
            <!-- ТЕЛО ТАБЛИЦЫ -->
            <tbody>
              <!-- Данные по времени -->
              <tr v-for="row in transformedData" :key="row.time">
                <!-- ФИКСИРОВАННЫЕ КОЛОНКИ -->
                <td class="text-left fixed-col datetime-col">
                  {{ formatDateWithTime(row.time) }}
                </td>
                <td class="text-center font-weight-bold fixed-col total-col">
                  {{ formatNumber(row.total_water_mass, 3) }}
                </td>
                
                <!-- ДАННЫЕ ТОЧЕК ТЕКУЩЕГО "ОКНА" -->
                <td 
                  v-for="(cellValue, cellIndex) in getPaginatedRowCells(row)" 
                  :key="cellIndex"
                  class="text-center"
                >
                  {{ cellValue }}
                </td>
              </tr>
              
              <!-- СТРОКА ИТОГОВ -->
              <tr class="totals-row">
                <!-- ФИКСИРОВАННЫЕ КОЛОНКИ ИТОГОВ -->
                <td class="text-left font-weight-bold fixed-col datetime-col">Итого за период</td>
                <td class="text-center font-weight-bold fixed-col total-col">
                  {{ formatNumber(columnTotals.total_water_mass, 3) }}
                </td>
                
                <!-- ИТОГИ ТОЧЕК ТЕКУЩЕГО "ОКНА" -->
                <td 
                  v-for="(totalCell, totalIndex) in getPaginatedTotalCells()" 
                  :key="'total-' + totalIndex"
                  class="text-center"
                  :class="{ 'font-weight-bold': shouldBeBold(totalIndex) }"
                >
                  {{ totalCell }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </v-card>

    <!-- Состояния: ошибка, загрузка, нет данных -->
    <div v-else-if="error" class="fill-height d-flex align-center justify-center pa-8">
      <v-alert type="error" variant="tonal" width="400">
        <template v-slot:prepend>
          <v-icon icon="mdi-alert-circle"></v-icon>
        </template>
        <div class="text-body-1">{{ error }}</div>
      </v-alert>
    </div>

    <div v-else class="fill-height d-flex align-center justify-center pa-8" style="min-height: 600px;">
      <div class="text-center">
        <v-icon icon="mdi-database-off" size="64" class="mb-3 text-grey-lighten-1"></v-icon>
        <div class="text-h6 text-grey">Нет данных для таблицы</div>
        <div class="text-caption text-grey mt-2">Выберите точки, период и нажмите "Загрузка"</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, watch, ref } from 'vue'
import { 
  formatNumber, 
  formatDateTime
} from '@/services/formatting.service'

const props = defineProps({
  data: {
    type: Array,
    default: () => []
  },
  error: {
    type: String,
    default: ''
  },
  startDate: {
    type: String,
    default: ''
  },
  endDate: {
    type: String,
    default: ''
  },
  filtersChanged: {
    type: Boolean,
    default: false
  }
})

// Реактивные данные
const transformedData = ref([])
const columnTotals = ref({ total_water_mass: 0, points: {} })

// ПАГИНАЦИЯ - СКОЛЬЗЯЩЕЕ ОКНО
const currentPage = ref(1)
const pointsPerPage = 2 // максимум 2 точки в "окне"

// Вычисляем период
const periodFromData = computed(() => {
  if (props.data.length === 0) return { startDate: '', endDate: '' }
  
  const dates = props.data.map(item => item.time ? new Date(item.time) : null).filter(Boolean)
  if (dates.length === 0) return { startDate: '', endDate: '' }
  
  return {
    startDate: new Date(Math.min(...dates)).toISOString(),
    endDate: new Date(Math.max(...dates)).toISOString()
  }
})

// Количество временных точек
const totalRecords = computed(() => transformedData.value.length)

// Список уникальных точек В ТОМ ЖЕ ПОРЯДКЕ, ЧТО И В PointSelector
const pointsList = computed(() => {
  const pointMap = new Map()
  
  // Сначала собираем все точки из данных
  props.data.forEach(item => {
    if (item.point_id && !pointMap.has(item.point_id)) {
      pointMap.set(item.point_id, {
        point_id: item.point_id,
        point_name: item.point_name,
        point_name_cyrillic: item.point_name_cyrillic,
        lpu_name: item.lpu_name,
        gis_name: item.gis_name,
        lpu_name_cyrillic: item.lpu_name_cyrillic,
        gis_name_cyrillic: item.gis_name_cyrillic
      })
    }
  })
  
  // Преобразуем в массив и сортируем по ID (как в PointSelector)
  return Array.from(pointMap.values())
    .sort((a, b) => a.point_id - b.point_id)
})

// ТОЧКИ ДЛЯ ТЕКУЩЕГО "СКОЛЬЗЯЩЕГО ОКНА"
const paginatedPoints = computed(() => {
  // Если точек меньше или равно 2 - показываем все
  if (pointsList.value.length <= pointsPerPage) {
    return pointsList.value
  }
  
  // Вычисляем начало "окна" с защитой от выхода за пределы
  const windowStart = Math.max(0, Math.min(
    pointsList.value.length - pointsPerPage, // максимальный сдвиг
    (currentPage.value - 1)                  // текущий сдвиг
  ))
  
  // Возвращаем точки для текущего "окна"
  return pointsList.value.slice(windowStart, windowStart + pointsPerPage)
})

// Общее количество "шагов" для скользящего окна
const totalPages = computed(() => {
  if (pointsList.value.length <= pointsPerPage) {
    return 1
  }
  // Формула: всего точек - точек в окне + 1
  // Пример: 4 точки, 2 в окне: 4 - 2 + 1 = 3 шага
  return pointsList.value.length - pointsPerPage + 1
})

// Сбрасываем пагинацию при изменении данных
watch(() => props.data, () => {
  currentPage.value = 1
}, { immediate: true })

// Получение названия точки - как в PointSelector (кириллическое)
function getDisplayPointName(point) {
  // Используем point_name_cyrillic, который конвертируется в PointSelector
  return point.point_name_cyrillic || point.point_name || `Точка ${point.point_id}`
}

// Форматирование даты и времени
function formatDateWithTime(dateTimeStr) {
  if (!dateTimeStr) return ''
  try {
    const date = new Date(dateTimeStr)
    // Формат: "31.05.2021 00:00"
    const day = date.getDate().toString().padStart(2, '0')
    const month = (date.getMonth() + 1).toString().padStart(2, '0')
    const year = date.getFullYear()
    const hours = date.getHours().toString().padStart(2, '0')
    const minutes = date.getMinutes().toString().padStart(2, '0')
    
    return `${day}.${month}.${year} ${hours}:${minutes}`
  } catch {
    return dateTimeStr
  }
}

// Форматирование массы воды (3 знака после запятой)
function formatWaterMass(value) {
  if (value === null || value === undefined || isNaN(value) || value === 0) return '-'
  return formatNumber(value, 3)
}

// Получение подзаголовки для текущего "окна"
function getPaginatedSubHeaders() {
  const subHeaders = []
  paginatedPoints.value.forEach(point => {
    subHeaders.push('ТТР (°C)', 'Влага (мг/м³)', 'Объем (м³)', 'Масса воды (кг)')
  })
  return subHeaders
}

// Получение ячеек строки для текущего "окна"
function getPaginatedRowCells(row) {
  const cells = []
  
  paginatedPoints.value.forEach(point => {
    const pointData = row.points[point.point_id]
    
    // Если данных для этой точки в это время нет (null)
    if (pointData === null) {
      cells.push('-', '-', '-', '-')
      return
    }
    
    // ЯВНЫЕ ПРОВЕРКИ каждого поля
    const dewPoint = pointData.dew_point != null ? formatNumber(pointData.dew_point, 1) : '-'
    const moisture = pointData.moisture_content != null ? formatNumber(pointData.moisture_content, 3) : '-'
    const volume = pointData.gas_flow != null ? formatNumber(pointData.gas_flow, 0) : '-'
    const mass = formatWaterMass(pointData.water_mass)
    
    cells.push(dewPoint, moisture, volume, mass)
  })
  
  return cells
}

// Получение ячеек итогов для текущего "окна"
function getPaginatedTotalCells() {
  const totalCells = []
  paginatedPoints.value.forEach(point => {
    const pointTotal = columnTotals.value.points[point.point_id]
    
    // ТТР - не считаем
    totalCells.push('-')
    
    // Влагосодержание - не считаем
    totalCells.push('-')
    
    // Объем - сумма
    const volume = pointTotal?.gas_flow != null ? formatNumber(pointTotal.gas_flow, 0) : '0'
    totalCells.push(volume)
    
    // Масса воды - сумма (3 знака после запятой)
    const mass = pointTotal?.water_mass != null ? formatNumber(pointTotal.water_mass, 3) : '0'
    totalCells.push(mass)
  })
  return totalCells
}

// Проверка, нужно ли делать ячейку жирной в итогах
function shouldBeBold(index) {
  // Индексы 2 и 3 (для каждой группы из 4 ячеек) - это объем и масса
  return (index % 4 === 2) || (index % 4 === 3)
}

// ПРЕОБРАЗОВАНИЕ ДАННЫХ - группировка по времени
function transformData() {
  if (!props.data || props.data.length === 0) {
    transformedData.value = []
    columnTotals.value = { total_water_mass: 0, points: {} }
    return
  }
  
  // 1. Создаем массив всех уникальных времен
  const allTimes = [...new Set(props.data.map(item => item.time))].sort((a, b) => 
    new Date(a).getTime() - new Date(b).getTime()
  )
  
  // 2. Создаем мап для всех точек с null значениями по умолчанию
  const allPointsTemplate = {}
  pointsList.value.forEach(point => {
    allPointsTemplate[point.point_id] = null
  })
  
  // 3. Создаем временную мапу с заполненным шаблоном
  const timeMap = new Map()
  
  allTimes.forEach(time => {
    timeMap.set(time, {
      time: time,
      total_water_mass: 0,
      points: { ...allPointsTemplate }  // Копируем шаблон для каждого времени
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
      
      // Суммируем только если есть значение
      if (item.water_mass !== null && item.water_mass !== undefined) {
        row.total_water_mass += item.water_mass
      }
    }
  })
  
  // 5. Преобразуем в массив
  transformedData.value = Array.from(timeMap.values())
  
  // 6. Рассчитываем итоги
  calculateColumnTotals()
}

// Расчет итогов
function calculateColumnTotals() {
  const totals = {
    total_water_mass: 0,
    points: {}
  }
  
  // Инициализация для каждой точки
  pointsList.value.forEach(point => {
    totals.points[point.point_id] = {
      gas_flow: 0,
      water_mass: 0
    }
  })
  
  // Суммирование
  transformedData.value.forEach(row => {
    totals.total_water_mass += (row.total_water_mass || 0)
    
    Object.entries(row.points).forEach(([pointId, pointData]) => {
      if (pointData === null) return // Пропускаем null значения
      
      if (!totals.points[pointId]) {
        totals.points[pointId] = { gas_flow: 0, water_mass: 0 }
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
  
  columnTotals.value = totals
}

// Отслеживаем изменения данных
watch(() => props.data, () => {
  transformData()
}, { immediate: true, deep: true })
</script>

<style scoped>
.data-table-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* Основной контейнер с фиксированной высотой */
.table-wrapper {
  position: relative;
  flex: 1;
  min-height: 0;
  height: 600px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 4px;
  overflow: hidden;
}

/* Внутренний контейнер */
.table-inner {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  overflow: auto;
}

/* Таблица с фиксированной компоновкой */
.data-table {
  min-width: 1393px; /* 140+133+(8*140) = 1393px для 2 точек */
  width: auto;
  border-collapse: collapse;
  table-layout: fixed;
}

/* ОБЩИЕ СВОЙСТВА ДЛЯ ВСЕХ ФИКСИРОВАННЫХ КОЛОНОК */
.fixed-col {
  position: sticky;
  left: 0;
  background-color: white;
  z-index: 10;
}

/* КОЛОНКА "ДАТА/ВРЕМЯ" */
.datetime-col {
  width: 140px !important;
  min-width: 140px;
  max-width: 140px;
}

/* КОЛОНКА "ИТОГО" */
.total-col {
  width: 133px !important;
  min-width: 133px;
  max-width: 133px;
  left: 140px;
  border-left: 2px solid rgba(0, 0, 0, 0.12) !important;
}

/* КОЛОНКИ ТОЧЕК (подстолбцы) */
.data-table th:not(.fixed-col),
.data-table td:not(.fixed-col) {
  width: 140px;
  min-width: 140px;
  max-width: 140px;
}

/* Заголовки точек (объединенные ячейки) */
.point-header {
  background-color: white !important;
  border: 1px solid rgba(0, 0, 0, 0.12) !important;
  border-bottom: 2px solid rgba(0, 0, 0, 0.12) !important;
  width: 560px !important; /* 4 * 140px */
}

/* HEAD таблицы - фиксированная */
.data-table thead {
  position: sticky;
  top: 0;
  z-index: 20;
  background-color: white !important;
}

/* ГРАНИЦЫ ДЛЯ ВСЕХ ЗАГОЛОВКОВ */
.data-table th {
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-bottom: 2px solid rgba(0, 0, 0, 0.12);
  padding: 8px 8px;
  background-color: white !important;
  font-weight: 600;
  font-size: 0.85rem;
}

.data-table td {
  border: 1px solid rgba(0, 0, 0, 0.12);
  padding: 6px 8px;
  background-color: white;
  font-size: 0.85rem;
}

/* Фиксированные колонки - чуть больше шрифт для читаемости */
.fixed-col {
  font-size: 0.9rem !important;
}

/* Строка итогов - ФИКСИРОВАННАЯ */
.totals-row {
  position: sticky;
  bottom: 0;
  z-index: 15;
  background-color: white !important;
}

.totals-row td {
  border-top: 2px solid rgba(0, 0, 0, 0.12) !important;
  font-weight: bold;
}

/* Стили для пагинации - ЧИСТЫЙ ВИД (без фона и рамки) */
.pagination-controls {
  /* БЕЗ фона и БЕЗ рамки */
  padding: 0 4px;
}

/* Стили для индикатора изменения фильтров */
.filters-changed-indicator {
  display: inline-block;
  margin-left: 12px;
}

.filters-changed-text {
  font-size: 1rem;
  font-weight: 700;
  color: #ff0000 !important;
  padding: 2px 8px;
  border-radius: 4px;
  background-color: transparent !important;
}

/* Эффект при наведении на строку */
.data-table tbody tr:hover td {
  background-color: rgba(0, 0, 0, 0.02) !important;
}

.data-table tbody tr:hover td.fixed-col {
  background-color: rgba(0, 0, 0, 0.05) !important;
}

/* Улучшенный скроллбар */
.table-inner::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

.table-inner::-webkit-scrollbar-track {
  background: #f1f1f1;
}

.table-inner::-webkit-scrollbar-thumb {
  background: #888;
  border-radius: 4px;
}

.table-inner::-webkit-scrollbar-thumb:hover {
  background: #555;
}

/* Для Firefox */
.table-inner {
  scrollbar-width: thin;
  scrollbar-color: #888 #f1f1f1;
}
</style>