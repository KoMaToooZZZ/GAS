<template>
  <div class="realtime-chart-container fill-height">
    <v-card v-if="hasData || ostValueLocal" variant="flat" class="fill-height d-flex flex-column">
      <!-- Заголовок с информацией о временном диапазоне (без надписи "Демо-режим") -->
      <v-card-title class="d-flex align-center flex-wrap flex-shrink-0">
        <div class="period-dates">
          <span class="text-h6 font-weight-medium">
            {{ formatCurrentTimeRange() }}
          </span>
        </div>
        
        <v-spacer></v-spacer>
        
        <v-chip color="primary" variant="flat" size="small">
          <v-icon icon="mdi-chart-line" size="small" class="mr-1"></v-icon>
          {{ totalMeasurements }} замеров
        </v-chip>
      </v-card-title>

      <!-- Основной контент - график -->
      <div class="chart-content-area flex-grow-1">
        <div ref="chartRef" class="echarts-chart"></div>
      </div>

      <!-- Пустой футер для компоновки -->
      <div class="flex-shrink-0" style="height: 8px;"></div>
    </v-card>

    <!-- Пустой график (нет данных) -->
    <div v-else class="fill-height d-flex align-center justify-center">
      <div class="text-center">
        <v-icon icon="mdi-chart-line" size="64" class="mb-3 text-grey-lighten-1"></v-icon>
        <div class="text-h6 text-grey">Нет данных для графика</div>
        <div class="text-caption text-grey mt-2">Выберите точки замера для начала</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, computed, nextTick } from 'vue'
import * as echarts from 'echarts'
import { formatNumber } from '@/services/formatting.service'
import { getPointInfo } from '@/services/points.service'
import { apiService } from '@/services/api'

const props = defineProps({
  selectedPoints: {
    type: Array,
    default: () => []
  },
  isActive: {
    type: Boolean,
    default: false
  }
})

// Реактивные данные
const chartRef = ref(null)
let chartInstance = null

// Хранилище данных по точкам: Map<pointId, PointData>
const pointsData = ref(new Map())

// ВИРТУАЛЬНОЕ время для отображения (шаг 2 минуты)
const VIRTUAL_START_DATE = '2025-06-10T09:32:00'
const virtualTime = ref(null) // Текущее виртуальное время
const virtualTimesList = ref([]) // Список всех виртуальных времен для отображения

// РЕАЛЬНОЕ время для запросов (данные из БД с 2020 года, шаг 1 час)
const REAL_START_DATE = '2020-01-01T00:00:00'
const realTimeIndex = ref(0) // Индекс реального часа

const timerId = ref(null)
const pendingPoints = ref(new Set()) // Точки, которые нужно добавить при следующем тике
const isFirstPointLoaded = ref(false) // Загружена ли первая точка

// Палитра цветов
const colorPalette = [
  '#4CAF50', '#2196F3', '#FF9800', '#9C27B0', '#00BCD4',
  '#FFC107', '#795548', '#607D8B', '#E91E63'
]

// ==================== Вспомогательные функции ====================

// Получение цвета для точки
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

// Получение кириллического названия точки
function getCyrillicPointName(pointId) {
  const pointInfo = getPointInfo(pointId)
  
  if (pointInfo) {
    if (pointInfo.point_name_cyrillic) {
      return pointInfo.point_name_cyrillic
    }
    
    const gisName = pointInfo.gis_name_cyrillic || pointInfo.gis_name || `ГИС-${pointId}`
    const lpuName = pointInfo.lpu_name_cyrillic || pointInfo.lpu_name || 'ЛПУ'
    
    return `${gisName}, ${lpuName}`
  }
  
  return `ГИС-${pointId}`
}

// Получение значения ОСТ
const ostValueLocal = computed(() => {
  for (const [_, pointData] of pointsData.value) {
    for (const measurement of pointData.measurements) {
      if (measurement.ost_value != null && !isNaN(measurement.ost_value)) {
        return measurement.ost_value
      }
    }
  }
  return null
})

// Вычисляемые свойства
const hasData = computed(() => {
  let total = 0
  pointsData.value.forEach(point => total += point.measurements.length)
  return total > 0
})

const totalMeasurements = computed(() => {
  let total = 0
  pointsData.value.forEach(point => total += point.measurements.length)
  return total
})

// Форматирование даты для отображения
function formatDisplayDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  const day = date.getDate().toString().padStart(2, '0')
  const month = (date.getMonth() + 1).toString().padStart(2, '0')
  const year = date.getFullYear()
  const hours = date.getHours().toString().padStart(2, '0')
  const minutes = date.getMinutes().toString().padStart(2, '0')
  return `${day}.${month}.${year} ${hours}:${minutes}`
}

// Форматирование диапазона для заголовка
function formatCurrentTimeRange() {
  if (virtualTimesList.value.length === 0) return ''
  
  const firstVirtual = virtualTimesList.value[0]
  const lastVirtual = virtualTimesList.value[virtualTimesList.value.length - 1]
  
  if (virtualTimesList.value.length === 1) {
    return formatDisplayDate(firstVirtual)
  }
  
  return `${formatDisplayDate(firstVirtual)} - ${formatDisplayDate(lastVirtual)}`
}

// Получение реального времени для запроса по индексу
function getRealTimeByIndex(index) {
  const date = new Date(REAL_START_DATE)
  date.setHours(date.getHours() + index)
  return date.toISOString()
}

// ==================== Загрузка данных ====================

// Загрузка замера для точки на определенный реальный час
async function loadMeasurementForHour(pointId, hourIndex) {
  try {
    const realTime = getRealTimeByIndex(hourIndex)
    // Запрашиваем небольшой диапазон вокруг нужного часа
    const startTime = new Date(new Date(realTime).getTime() - 2 * 60 * 60 * 1000).toISOString()
    const endTime = new Date(new Date(realTime).getTime() + 2 * 60 * 60 * 1000).toISOString()
    
    const params = {
      start_time: startTime,
      end_time: endTime,
      aggregation: 'STEP_1H',
      point_id: pointId
    }
    
    const response = await apiService.getDataWithCalculations(params)
    
    if (response.success && response.data && response.data.length > 0) {
      // Ищем замер, ближайший к запрашиваемому времени
      const targetTimestamp = new Date(realTime).getTime()
      
      let closestMeasurement = null
      let minTimeDiff = Infinity
      
      response.data.forEach(item => {
        if (item.moisture_content != null) {
          const itemTime = new Date(item.time).getTime()
          const timeDiff = Math.abs(itemTime - targetTimestamp)
          
          if (timeDiff < minTimeDiff) {
            minTimeDiff = timeDiff
            closestMeasurement = item
          }
        }
      })
      
      if (closestMeasurement) {
        return {
          realTime: closestMeasurement.time,
          value: closestMeasurement.moisture_content,
          ost_value: closestMeasurement.moisture_content_ost
        }
      }
    }
    
    return null
  } catch (err) {
    console.error(`Ошибка загрузки для точки ${pointId} час ${hourIndex}:`, err)
    return null
  }
}

// Загрузка первой точки
async function loadFirstPoint(pointId) {
  // Загружаем данные для часа 0 (2020-01-01 00:00)
  const measurement = await loadMeasurementForHour(pointId, 0)
  
  if (measurement) {
    // Устанавливаем начальное виртуальное время
    virtualTime.value = VIRTUAL_START_DATE
    virtualTimesList.value = [VIRTUAL_START_DATE]
    
    // Создаем запись для точки с первым замером
    pointsData.value.set(pointId, {
      pointId,
      pointName: getCyrillicPointName(pointId),
      color: getPointColor(pointId),
      measurements: [{
        virtualTime: VIRTUAL_START_DATE,
        realTime: measurement.realTime,
        value: measurement.value,
        ost_value: measurement.ost_value
      }]
    })
    
    console.log(`Первая точка ${pointId} загружена:`, {
      virtualTime: VIRTUAL_START_DATE,
      realTime: measurement.realTime,
      value: measurement.value
    })
    
    return true
  } else {
    console.warn(`Нет данных для первой точки ${pointId}`)
    return false
  }
}

// Добавление новой точки в ожидающие
function addPendingPoint(pointId) {
  pendingPoints.value.add(pointId)
  console.log(`Точка ${pointId} добавлена в ожидающие`)
}

// Загрузка всех ожидающих точек на текущий реальный час
async function loadPendingPoints() {
  if (pendingPoints.value.size === 0 || !virtualTime.value) return
  
  console.log(`Загрузка ${pendingPoints.value.size} ожидающих точек на час ${realTimeIndex.value}, виртуальное время ${virtualTime.value}`)
  
  const loadPromises = []
  
  for (const pointId of pendingPoints.value) {
    loadPromises.push(
      loadMeasurementForHour(pointId, realTimeIndex.value).then(measurement => {
        if (measurement) {
          pointsData.value.set(pointId, {
            pointId,
            pointName: getCyrillicPointName(pointId),
            color: getPointColor(pointId),
            measurements: [{
              virtualTime: virtualTime.value,
              realTime: measurement.realTime,
              value: measurement.value,
              ost_value: measurement.ost_value
            }]
          })
          console.log(`Точка ${pointId} загружена на виртуальное время ${virtualTime.value}`)
        } else {
          console.warn(`Нет данных для точки ${pointId} на час ${realTimeIndex.value}`)
          // Добавляем точку с пустым массивом, чтобы она появилась в списке
          pointsData.value.set(pointId, {
            pointId,
            pointName: getCyrillicPointName(pointId),
            color: getPointColor(pointId),
            measurements: []
          })
        }
      })
    )
  }
  
  await Promise.all(loadPromises)
  pendingPoints.value.clear()
}

// Загрузка нового замера для всех существующих точек
async function loadNextMeasurements() {
  if (pointsData.value.size === 0) return
  
  // Увеличиваем индекс реального времени
  realTimeIndex.value++
  
  // Увеличиваем виртуальное время на 2 минуты
  if (virtualTime.value) {
    const newVirtualTime = new Date(new Date(virtualTime.value).getTime() + 2 * 60 * 1000).toISOString()
    virtualTime.value = newVirtualTime
    virtualTimesList.value.push(newVirtualTime)
    
    // Ограничиваем список виртуальных времен до 20
    if (virtualTimesList.value.length > 20) {
      virtualTimesList.value = virtualTimesList.value.slice(-20)
    }
  }
  
  console.log(`Загрузка замера #${realTimeIndex.value} (реальный час), виртуальное время: ${virtualTime.value}`)
  
  const loadPromises = []
  
  for (const [pointId, pointData] of pointsData.value) {
    loadPromises.push(
      loadMeasurementForHour(pointId, realTimeIndex.value).then(measurement => {
        if (measurement && virtualTime.value) {
          pointData.measurements.push({
            virtualTime: virtualTime.value,
            realTime: measurement.realTime,
            value: measurement.value,
            ost_value: measurement.ost_value
          })
          
          // Ограничиваем до 20 замеров
          if (pointData.measurements.length > 20) {
            pointData.measurements = pointData.measurements.slice(-20)
          }
          
          console.log(`Точка ${pointId}: добавлен замер на виртуальное время ${virtualTime.value}, значение: ${measurement.value}`)
        }
      })
    )
  }
  
  await Promise.all(loadPromises)
}

// ==================== Управление таймером ====================

function startTimer() {
  if (timerId.value) return
  
  console.log('Запуск таймера real-time режима')
  
  timerId.value = setInterval(async () => {
    if (!props.isActive) return
    
    try {
      // Сначала загружаем ожидающие точки (если есть)
      if (pendingPoints.value.size > 0) {
        await loadPendingPoints()
      }
      
      // Затем загружаем новые замеры для всех точек
      await loadNextMeasurements()
      
      // Обновляем график
      await updateChart()
    } catch (err) {
      console.error('Ошибка в таймере:', err)
    }
  }, 5000)
}

function stopTimer() {
  if (timerId.value) {
    console.log('Остановка таймера real-time режима')
    clearInterval(timerId.value)
    timerId.value = null
  }
}

// Полная очистка всех данных
function clearAllData() {
  console.log('Полная очистка данных real-time режима')
  stopTimer()
  pointsData.value.clear()
  virtualTime.value = null
  virtualTimesList.value = []
  realTimeIndex.value = 0
  pendingPoints.value.clear()
  isFirstPointLoaded.value = false
  
  if (chartInstance) {
    chartInstance.clear()
    updateChart()
  }
}

// ==================== Работа с графиком ====================

// Инициализация графика
function initChart() {
  if (!chartRef.value) return
  
  nextTick(() => {
    try {
      if (chartInstance) {
        chartInstance.dispose()
      }
      
      chartInstance = echarts.init(chartRef.value)
      updateChart()
      
      // Добавляем обработчик для dataZoom
      chartInstance.on('dataZoom', handleDataZoom)
      
    } catch (err) {
      console.error('Ошибка создания графика:', err)
    }
  })
}

// Обработчик изменения dataZoom
function handleDataZoom() {
  if (!chartInstance) return
  enforceRightPadding()
}

// Принудительное соблюдение правила 2/3
function enforceRightPadding() {
  if (!chartInstance || !hasData.value) return
  
  const option = chartInstance.getOption()
  const dataZoom = option.dataZoom[0]
  
  if (!dataZoom) return
  
  const startValue = dataZoom.startValue
  const endValue = dataZoom.endValue
  
  if (!startValue || !endValue) return
  
  // Находим самое последнее виртуальное время
  let lastVirtualTime = null
  
  pointsData.value.forEach(point => {
    if (point.measurements.length > 0) {
      const pointLastTime = new Date(point.measurements[point.measurements.length - 1].virtualTime).getTime()
      if (!lastVirtualTime || pointLastTime > lastVirtualTime) {
        lastVirtualTime = pointLastTime
      }
    }
  })
  
  if (!lastVirtualTime) return
  
  // Проверяем, что последняя точка не правее 2/3 видимой области
  const visibleRange = endValue - startValue
  const expectedLastPosition = startValue + visibleRange * 0.67
  
  if (lastVirtualTime > expectedLastPosition) {
    const newStartValue = lastVirtualTime - visibleRange * 0.67
    
    chartInstance.setOption({
      dataZoom: [{
        startValue: newStartValue,
        endValue: newStartValue + visibleRange
      }]
    })
  }
}

// Обновление графика
async function updateChart() {
  if (!chartInstance) {
    initChart()
    return
  }
  
  const series = []
  
  // Формируем серии для каждой точки
  pointsData.value.forEach(pointData => {
    if (pointData.measurements.length === 0) return
    
    // Сортируем замеры по виртуальному времени
    const sortedMeasurements = [...pointData.measurements].sort((a, b) => 
      new Date(a.virtualTime).getTime() - new Date(b.virtualTime).getTime()
    )
    
    const data = sortedMeasurements.map(m => [
      new Date(m.virtualTime).getTime(),
      m.value
    ])
    
    series.push({
      name: pointData.pointName,
      type: 'line',
      data: data,
      smooth: true,
      lineStyle: {
        width: 2,
        color: pointData.color
      },
      itemStyle: {
        color: pointData.color
      },
      symbol: 'circle',
      symbolSize: 4,
      showSymbol: data.length < 50,
      connectNulls: false,
      animation: false
    })
  })
  
  // Добавляем красную линию ОСТ
  if (ostValueLocal.value != null && hasData.value && virtualTimesList.value.length > 0) {
    const firstVirtual = new Date(virtualTimesList.value[0]).getTime()
    const lastVirtual = new Date(virtualTimesList.value[virtualTimesList.value.length - 1]).getTime()
    const timeRange = lastVirtual - firstVirtual
    const rightPadding = timeRange * 0.5
    
    series.push({
      name: 'Пороговое значение влагосодержания по ОСТ',
      type: 'line',
      data: [
        [firstVirtual, ostValueLocal.value],
        [lastVirtual + rightPadding, ostValueLocal.value]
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
            <div>${formatNumber(ostValueLocal.value)} мг/м³</div>
          </div>`
        }
      },
      zlevel: 1
    })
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
                Пороговое значение: ${formatNumber(ostValueLocal.value)} мг/м³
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
        startValue: null,
        endValue: null,
        minValueSpan: 2 * 60 * 1000, // Минимум 2 минуты
        maxValueSpan: 60 * 60 * 1000 * 24 * 60 // Максимум 60 дней
      }
    ]
  }
  
  // Устанавливаем начальный dataZoom для соблюдения правила 2/3
  if (hasData.value && virtualTimesList.value.length > 0) {
    const firstVirtual = new Date(virtualTimesList.value[0]).getTime()
    const lastVirtual = new Date(virtualTimesList.value[virtualTimesList.value.length - 1]).getTime()
    const timeRange = lastVirtual - firstVirtual
    const padding = timeRange * 0.5
    
    chartOption.dataZoom[0].startValue = firstVirtual
    chartOption.dataZoom[0].endValue = lastVirtual + padding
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

// ==================== Вотчеры ====================

// Следим за выбранными точками
watch(() => props.selectedPoints, async (newPoints, oldPoints) => {
  if (!props.isActive) return
  
  const added = newPoints.filter(id => !oldPoints.includes(id))
  const removed = oldPoints.filter(id => !newPoints.includes(id))
  
  console.log('Изменение выбранных точек:', { added, removed })
  
  // Удаляем точки
  for (const pointId of removed) {
    pointsData.value.delete(pointId)
    pendingPoints.value.delete(pointId)
  }
  
  // Добавляем новые точки
  for (const pointId of added) {
    if (!isFirstPointLoaded.value) {
      // Первая точка - загружаем сразу
      const success = await loadFirstPoint(pointId)
      if (success) {
        isFirstPointLoaded.value = true
        startTimer()
      }
    } else {
      // Последующие точки - в ожидающие
      addPendingPoint(pointId)
    }
  }
  
  // Если не осталось точек
  if (pointsData.value.size === 0) {
    console.log('Нет выбранных точек, остановка таймера')
    stopTimer()
    virtualTime.value = null
    virtualTimesList.value = []
    realTimeIndex.value = 0
    isFirstPointLoaded.value = false
  }
  
  await updateChart()
}, { deep: true })

// Следим за активностью режима
watch(() => props.isActive, (active) => {
  console.log('Изменение активности режима:', active)
  
  if (!active) {
    clearAllData()
  } else if (props.selectedPoints.length > 0 && !isFirstPointLoaded.value) {
    // При активации, если есть точки, загружаем первую
    const firstPoint = props.selectedPoints[0]
    loadFirstPoint(firstPoint).then(success => {
      if (success) {
        isFirstPointLoaded.value = true
        
        // Остальные точки добавляем в ожидающие
        for (let i = 1; i < props.selectedPoints.length; i++) {
          pendingPoints.value.add(props.selectedPoints[i])
        }
        
        startTimer()
        updateChart()
      }
    })
  }
})

// ==================== Жизненный цикл ====================

onMounted(() => {
  console.log('RealtimeChart смонтирован')
  window.addEventListener('resize', handleResize)
  initChart()
})

onUnmounted(() => {
  console.log('RealtimeChart размонтирован')
  window.removeEventListener('resize', handleResize)
  clearAllData()
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
})
</script>

<style scoped>
.realtime-chart-container {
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
</style>