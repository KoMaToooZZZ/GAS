<template>
  <div class="chart-container fill-height">
    <v-card v-if="data.length > 0" variant="flat" class="fill-height d-flex flex-column">
      <!-- Заголовок и информация -->
      <v-card-title class="d-flex align-center flex-wrap flex-shrink-0">
        <div class="d-flex align-center">
          <v-icon icon="mdi-chart-line" class="mr-2" color="primary"></v-icon>
          <span class="text-h6 font-weight-medium">
            Влагосодержание газа за период: 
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

        <!-- НОВЫЙ ИНДИКАТОР ПРЕВЫШЕНИЯ НОРМАТИВА (резкое мигание) -->
        <div v-if="hasExceedance" class="exceedance-indicator ml-2" :class="{ 'blink-hard': hasExceedance }">
          <v-icon icon="mdi-alert" size="small" class="mr-1"></v-icon>
          <span>Превышение норматива</span>
        </div>
        
        <v-spacer></v-spacer>
        <v-chip color="primary" variant="flat" size="small">
          <v-icon icon="mdi-database" size="small" class="mr-1"></v-icon>
          {{ data.length }} записей
        </v-chip>
      </v-card-title>

      <!-- Основной контент - график -->
      <div class="chart-content-area flex-grow-1">
        <div ref="chartRef" class="echarts-chart"></div>
      </div>

      <!-- Пустой футер для компоновки -->
      <div class="flex-shrink-0" style="height: 8px;"></div>
    </v-card>

    <!-- Состояния (остается без изменений) -->
    <div v-else-if="loading" class="fill-height d-flex align-center justify-center">
      <div class="text-center">
        <v-progress-circular indeterminate size="48"></v-progress-circular>
        <div class="mt-4">Загрузка данных...</div>
      </div>
    </div>

    <div v-else-if="error" class="fill-height d-flex align-center justify-center">
      <v-alert type="error" variant="tonal" width="400">
        <template v-slot:prepend>
          <v-icon icon="mdi-alert-circle"></v-icon>
        </template>
        <div class="text-body-1">{{ error }}</div>
      </v-alert>
    </div>

    <div v-else class="fill-height d-flex align-center justify-center" style="min-height: 600px;">
      <div class="text-center">
        <v-icon icon="mdi-chart-line" size="64" class="mb-3 text-grey-lighten-1"></v-icon>
        <div class="text-h6 text-grey">Нет данных для графика</div>
        <div class="text-caption text-grey mt-2">Выберите точки, период и нажмите "Загрузка"</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, computed } from 'vue'
import * as echarts from 'echarts'
import { formatNumber, formatDateTime } from '@/services/formatting.service'
import { getPointInfo } from '@/services/points.service'

const props = defineProps({
  data: {
    type: Array,
    default: () => []
  },
  loading: {
    type: Boolean,
    default: false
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
const chartRef = ref(null)
let chartInstance = null

// Вычисляем период из загруженных данных
const periodFromData = computed(() => {
  if (props.data.length === 0) {
    return { startDate: '', endDate: '' }
  }
  
  let minDate = null
  let maxDate = null
  
  props.data.forEach(item => {
    if (item.time) {
      const date = new Date(item.time)
      if (!minDate || date < minDate) minDate = date
      if (!maxDate || date > maxDate) maxDate = date
    }
  })
  
  return {
    startDate: minDate ? minDate.toISOString() : '',
    endDate: maxDate ? maxDate.toISOString() : ''
  }
})

// Получаем значение ОСТ из данных
const ostValue = computed(() => {
  if (props.data.length === 0) return null
  
  const firstWithOst = props.data.find(item => 
    item.moisture_content_ost != null && 
    !isNaN(item.moisture_content_ost)
  )
  
  return firstWithOst ? firstWithOst.moisture_content_ost : null
})

// НОВОЕ: Вычисляем, есть ли превышение норматива
const hasExceedance = computed(() => {
  if (!ostValue.value || props.data.length === 0) return false
  
  // Проверяем каждую запись на превышение ОСТ
  return props.data.some(item => 
    item.moisture_content != null && 
    item.moisture_content > ostValue.value
  )
})

// Функция для получения кириллического названия точки
function getCyrillicPointName(item) {
  const pointInfo = getPointInfo(item.point_id)
  
  if (pointInfo) {
    if (pointInfo.point_name_cyrillic) {
      return pointInfo.point_name_cyrillic
    }
    
    const gisName = pointInfo.gis_name_cyrillic || pointInfo.gis_name || `ГИС-${item.point_id}`
    const lpuName = pointInfo.lpu_name_cyrillic || pointInfo.lpu_name || 'ЛПУ'
    
    return `${gisName}, ${lpuName}`
  }
  
  if (item.point_name_cyrillic) {
    return item.point_name_cyrillic
  }
  
  if (item.point_name) {
    return item.point_name
  }
  
  return `ГИС-${item.point_id}`
}

// Палитра цветов
const colorPalette = [
  '#4CAF50', '#2196F3', '#FF9800', '#9C27B0', '#00BCD4',
  '#FFC107', '#795548', '#607D8B', '#E91E63'
]

// Хеш-функция для цвета
function getPointColor(pointId) {
  if (!pointId) return colorPalette[0]
  
  let hash = 0
  const pointIdStr = String(pointId)
  for (let i = 0; i < pointIdStr.length; i++) {
    hash = pointIdStr.charCodeAt(i) + ((hash << 5) - hash)
  }
  
  const index = Math.abs(hash) % colorPalette.length
  return colorPalette[index]
}

// Инициализация графика
function initChart() {
  if (!props.data.length || !chartRef.value) return
  
  nextTick(() => {
    try {
      if (chartInstance) {
        chartInstance.dispose()
      }
      
      chartInstance = echarts.init(chartRef.value)
      updateChart()
      
    } catch (err) {
      console.error('Ошибка создания графика:', err)
    }
  })
}

// Обновление графика
function updateChart() {
  if (!chartInstance || !props.data.length) return
  
  const series = []
  
  // Группируем данные по точкам
  const dataByPoint = {}
  props.data.forEach(item => {
    if (!dataByPoint[item.point_id]) {
      dataByPoint[item.point_id] = []
    }
    dataByPoint[item.point_id].push(item)
  })
  
  // Для каждой точки создаем серию
  Object.keys(dataByPoint).forEach((pointId) => {
    const pointData = dataByPoint[pointId]
    
    // СОРТИРУЕМ ДАННЫЕ ПО ВРЕМЕНИ
    pointData.sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime())
    
    const moistureSeries = pointData
      .filter(item => item.moisture_content != null)
      .map(item => {
        const time = new Date(item.time).getTime()
        return [time, item.moisture_content]
      })
    
    if (moistureSeries.length > 0) {
      const pointColor = getPointColor(pointId)
      const pointName = getCyrillicPointName(pointData[0])
      
      series.push({
        name: pointName,
        type: 'line',
        data: moistureSeries,
        smooth: true,
        lineStyle: {
          width: 2,
          color: pointColor
        },
        itemStyle: {
          color: pointColor
        },
        symbol: 'circle',
        symbolSize: 4,
        showSymbol: moistureSeries.length < 50,
        connectNulls: false,
        animation: false
      })
    }
  })
  
  // ДОБАВЛЯЕМ КРАСНУЮ ПУНКТИРНУЮ ЛИНИЮ ОСТ
  if (ostValue.value != null) {
    const times = props.data
      .filter(item => item.time)
      .map(item => new Date(item.time).getTime())
    
    if (times.length > 0) {
      const minTime = Math.min(...times)
      const maxTime = Math.max(...times)
      
      series.push({
        name: 'Пороговое значение влагосодержания по ОСТ',
        type: 'line',
        data: [
          [minTime, ostValue.value],
          [maxTime, ostValue.value]
        ],
        lineStyle: {
          color: '#ff0000',
          width: 2,
          type: 'dashed'
        },
        itemStyle: {
          color: '#ff0000'
        },
        symbol: 'none',
        showSymbol: false,
        tooltip: {
          show: true,
          formatter: function(params) {
            return `<div style="padding: 5px;">
              <div style="color: #ff0000; font-weight: bold; margin-bottom: 5px;">
                Пороговое значение влагосодержания по ОСТ
              </div>
              <div>${formatNumber(ostValue.value)} мг/м³</div>
            </div>`
          }
        },
        zlevel: 1
      })
    }
  }
  
  // Настройки графика
  const chartOption = {
    title: { show: false },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: function(params) {
        let result = `<div style="padding: 5px;">`
        
        const sortedParams = [...params].sort((a, b) => 
          a.seriesName.localeCompare(b.seriesName)
        )
        
        sortedParams.forEach(param => {
          if (param.seriesName !== 'Пороговое значение влагосодержания по ОСТ') {
            const date = new Date(param.value[0])
            const moistureValue = param.value[1]
            const seriesName = param.seriesName
            const color = param.color
            
            if (moistureValue != null) {
              result += `
                <div style="margin-bottom: 3px;">
                  <span style="display:inline-block;width:10px;height:10px;background:${color};border-radius:50%;margin-right:5px;vertical-align:middle;"></span>
                  <span style="vertical-align:middle;">
                    <strong>${seriesName}</strong>: ${formatNumber(moistureValue)} мг/м³
                  </span>
                </div>
              `
            }
          }
        })
        
        const ostParam = params.find(p => p.seriesName === 'Пороговое значение влагосодержания по ОСТ')
        if (ostParam) {
          result += `
            <hr style="margin:8px 0;border:none;border-top:1px solid #ddd;">
            <div style="margin-bottom: 3px;">
              <span style="display:inline-block;width:10px;height:10px;background:#ff0000;border-radius:50%;margin-right:5px;vertical-align:middle;"></span>
              <span style="vertical-align:middle; color: #ff0000; font-weight: bold;">
                Пороговое значение: ${formatNumber(ostValue.value)} мг/м³
              </span>
            </div>
          `
        }
        
        if (params[0]) {
          const date = new Date(params[0].value[0])
          result += `<hr style="margin:8px 0;border:none;border-top:1px solid #ddd;">`
          result += `<strong>${date.toLocaleString('ru-RU')}</strong>`
        }
        result += `</div>`
        
        return result
      }
    },
    legend: {
      type: 'scroll',
      bottom: 0,
      padding: [5, 0, 0, 0],
      textStyle: { fontSize: 11, lineHeight: 14 },
      data: series
        .filter(s => s.name !== 'Пороговое значение влагосодержания по ОСТ')
        .map(s => s.name)
    },
    xAxis: {
      type: 'time',
      name: 'Дата, время',
      nameLocation: 'middle',
      nameGap: 35,
      axisLabel: {
        formatter: function(value) {
          const date = new Date(value)
          return date.toLocaleDateString('ru-RU') + '\n' + 
                 date.toLocaleTimeString('ru-RU', { 
                   hour: '2-digit', 
                   minute: '2-digit',
                   hour12: false 
                 })
        },
        rotate: 0
      },
      splitLine: {
        show: true,
        lineStyle: { type: 'dashed', color: '#e0e0e0' }
      }
    },
    yAxis: {
      type: 'value',
      name: 'Влагосодержание, мг/м³',
      nameLocation: 'middle',
      nameGap: 40,
      axisLabel: { formatter: '{value}' },
      splitLine: {
        show: true,
        lineStyle: { type: 'dashed', color: '#e0e0e0' }
      }
    },
    series: series,
    grid: {
      left: '60',
      right: '20',
      bottom: series.length > 2 ? '100' : '80',
      top: '30',
      containLabel: false
    },
    dataZoom: [
      {
        type: 'inside',
        xAxisIndex: 0,
        start: 0,
        end: 100
      }
    ]
  }
  
  chartInstance.setOption(chartOption, true)
  chartInstance.resize()
}

// Обработчик ресайза
function handleResize() {
  if (chartInstance) {
    chartInstance.resize()
  }
}

// Инициализация при монтировании
onMounted(() => {
  window.addEventListener('resize', handleResize)
  initChart()
})

// Очистка при размонтировании
onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})

// Реакция на изменение данных
watch(() => props.data, () => {
  nextTick(() => {
    initChart()
  })
}, { deep: true })

watch(() => props.loading, () => {
  if (!props.loading && props.data.length > 0) {
    nextTick(() => {
      initChart()
    })
  }
})
</script>

<style scoped>
.chart-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.chart-content-area {
  flex: 1;
  min-height: 0;
  position: relative;
}

.echarts-chart {
  width: 100%;
  height: 100%;
  min-height: 300px;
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

/* НОВЫЙ СТИЛЬ ДЛЯ ИНДИКАТОРА ПРЕВЫШЕНИЯ */
.exceedance-indicator {
  display: inline-flex;
  align-items: center;
  background-color: #ff0000;
  color: white;
  font-weight: 700;
  font-size: 0.9rem;
  padding: 4px 12px;
  border-radius: 20px;
  box-shadow: 0 2px 8px rgba(255, 0, 0, 0.4);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

/* РЕЗКОЕ МИГАНИЕ (без плавности) */
.blink-hard {
  animation: hard-blink 1s step-end infinite;
}

@keyframes hard-blink {
  0%, 50% {
    opacity: 1;
    background-color: #ff0000;
    box-shadow: 0 2px 8px rgba(255, 0, 0, 0.8);
  }
  51%, 100% {
    opacity: 0;
    background-color: #ff0000;
    box-shadow: none;
  }
}

/* Адаптивность */
@media (max-width: 960px) {
  .filters-changed-text {
    font-size: 0.875rem;
  }
  
  .exceedance-indicator {
    font-size: 0.8rem;
    padding: 3px 8px;
  }
}

@media (max-width: 600px) {
  .filters-changed-text {
    font-size: 0.75rem;
  }
  
  .exceedance-indicator {
    font-size: 0.7rem;
    padding: 2px 6px;
  }
}
</style>