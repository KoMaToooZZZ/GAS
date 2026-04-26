<template>
  <v-card variant="outlined" class="fill-height d-flex flex-column">
    <v-card-title class="d-flex align-center justify-space-between py-3 flex-shrink-0">
      <div class="d-flex align-center">
        <v-icon icon="mdi-map-marker-multiple" class="mr-2"></v-icon>
        <span class="text-h6">Точки замера</span>
      </div>
      <v-chip v-if="selectedPoints.length > 0" color="primary" size="small" class="flex-shrink-0">
        {{ selectedPoints.length }} выбрано
      </v-chip>
    </v-card-title>
    
    <v-card-text class="flex-grow-1 d-flex flex-column pa-3" style="min-height: 0; overflow: hidden;">
      <!-- Сообщение об ошибке -->
      <v-alert
        v-if="error"
        type="error"
        variant="tonal"
        density="compact"
        class="mb-3 flex-shrink-0"
      >
        <template v-slot:prepend>
          <v-icon icon="mdi-alert-circle"></v-icon>
        </template>
        {{ error }}
      </v-alert>
      
      <!-- Фильтр по ЛПУ (показываем только если есть точки) -->
      <div v-if="pointsList.length > 0" class="flex-shrink-0 mb-3">
        <v-select
          v-model="selectedLpuFilter"
          :items="lpuOptions"
          item-title="title"
          item-value="value"
          label="Фильтр по ЛПУ"
          density="compact"
          variant="outlined"
          hide-details
          clearable
        >
          <template v-slot:selection="{ item }">
            <v-chip size="small" color="primary">
              {{ item.title }}
            </v-chip>
          </template>
        </v-select>
      </div>
      
      <!-- КОНТЕЙНЕР СПИСКА ТОЧЕК С ФИКСИРОВАННОЙ ВЫСОТОЙ И ВНУТРЕННИМ СКРОЛЛОМ -->
      <div class="points-container-wrapper flex-grow-1" style="min-height: 0; overflow: hidden;">
        <div class="points-container">
          
          <!-- Состояние: данные загружены и есть точки -->
          <v-list v-if="pointsList.length > 0" density="compact" class="pa-0">
            <v-list-item
              v-for="point in filteredPoints"
              :key="point.value"
              class="pa-0 mb-1"
            >
              <v-checkbox
                v-model="selectedPoints"
                :value="point.value"
                hide-details
                density="compact"
                class="ma-0"
                @change="handleSelectionChange"
              >
                <template v-slot:label>
                  <!-- ТОЛЬКО point_name, переведенный в кириллицу -->
                  <div class="font-weight-medium text-body-2 ml-2">
                    {{ convertToCyrillic(point.point_name) }}
                  </div>
                </template>
              </v-checkbox>
            </v-list-item>
            
            <!-- Сообщение если нет точек после фильтрации -->
            <div v-if="filteredPoints.length === 0 && pointsList.length > 0" class="no-points-message">
              <v-icon icon="mdi-filter-off" size="48" class="text-grey-lighten-1 mb-3"></v-icon>
              <div class="text-body-2 text-grey">Нет точек для выбранного ЛПУ</div>
              <v-btn 
                size="small" 
                variant="text" 
                color="primary" 
                class="mt-2"
                @click="selectedLpuFilter = null"
              >
                Сбросить фильтр
              </v-btn>
            </div>
          </v-list>
          
          <!-- Состояние: загрузка -->
          <div v-else-if="loading" class="loading-message">
            <v-progress-circular indeterminate size="48" color="primary" class="mb-4"></v-progress-circular>
            <div class="text-h6 text-grey">Загрузка точек...</div>
            <div class="text-caption text-grey mt-2">Подключение к базе данных</div>
          </div>
          
          <!-- Состояние: ошибка -->
          <div v-else-if="error" class="error-message">
            <v-icon icon="mdi-alert-circle-outline" size="64" class="text-red-lighten-1 mb-4"></v-icon>
            <div class="text-h6 text-grey mb-2">Ошибка загрузки</div>
            <div class="text-body-2 text-grey mb-4">{{ error }}</div>
          </div>
          
          <!-- Состояние: начальное (нет точек, нет загрузка, нет ошибки) -->
          <div v-else class="initial-message">
            <v-icon icon="mdi-map-marker-question" size="64" class="text-grey-lighten-1 mb-4"></v-icon>
            <div class="text-h6 text-grey mb-2">Выберите точки замера</div>
            <div class="text-body-2 text-grey mb-4">Точки будут загружены автоматически</div>
          </div>
        </div>
      </div>
      
      <!-- Подсказка -->
      <div class="mt-3 text-caption text-grey d-flex align-center flex-shrink-0">
        <v-icon icon="mdi-information" size="small" class="mr-1"></v-icon>
        Выберите одну или несколько точек для отображения
      </div>
    </v-card-text>
  </v-card>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { apiService } from '@/services/api'

const props = defineProps({
  modelValue: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:modelValue'])

// Очищаем массив точек - начинаем пустым
const pointsList = ref([])
const selectedPoints = ref([...props.modelValue])
const selectedLpuFilter = ref(null)
const loading = ref(false)
const error = ref('')

// Функция для конвертации латиницы в кириллицу
function convertToCyrillic(text) {
  if (!text) return ''
  
  // Словарь для обратной транслитерации (латиница → кириллица)
  const translitMap = {
    // Одиночные буквы
    'a': 'а', 'b': 'б', 'c': 'ц', 'd': 'д', 'e': 'е',
    'f': 'ф', 'g': 'г', 'h': 'х', 'i': 'и', 'j': 'й',
    'k': 'к', 'l': 'л', 'm': 'м', 'n': 'н', 'o': 'о',
    'p': 'п', 'q': 'к', 'r': 'р', 's': 'с', 't': 'т',
    'u': 'у', 'v': 'в', 'w': 'в', 'x': 'кс', 'y': 'ы',
    'z': 'з',
    'A': 'А', 'B': 'Б', 'C': 'Ц', 'D': 'Д', 'E': 'Е',
    'F': 'Ф', 'G': 'Г', 'H': 'Х', 'I': 'И', 'J': 'Й',
    'K': 'К', 'L': 'Л', 'M': 'М', 'N': 'Н', 'O': 'О',
    'P': 'П', 'Q': 'К', 'R': 'Р', 'S': 'С', 'T': 'Т',
    'U': 'У', 'V': 'В', 'W': 'В', 'X': 'Кс', 'Y': 'Ы',
    'Z': 'З',
    
    // Сочетания (для английских названий)
    'sh': 'ш', 'ch': 'ч', 'zh': 'ж', 'kh': 'х', 'ts': 'ц',
    'ya': 'я', 'yo': 'ё', 'yu': 'ю', 'ye': 'е',
    'Sh': 'Ш', 'Ch': 'Ч', 'Zh': 'Ж', 'Kh': 'Х', 'Ts': 'Ц',
    'Ya': 'Я', 'Yo': 'Ё', 'Yu': 'Ю', 'Ye': 'Е',
    'SH': 'Ш', 'CH': 'Ч', 'ZH': 'Ж', 'KH': 'Х', 'TS': 'Ц',
    'YA': 'Я', 'YO': 'Ё', 'YU': 'Ю', 'YE': 'Е',
    
    // Специальные замены для GIS и LPU
    'GIS': 'ГИС',
    'LPU': 'ЛПУ',
    'MG': 'МГ',
    'Gis': 'Гис',
    'Lpu': 'Лпу',
    'Mg': 'Мг',
    'gis': 'гис',
    'lpu': 'лпу',
    'mg': 'мг'
  }
  
  let result = text
  
  // Заменяем специальные сочетания
  result = result.replace(/GIS/g, 'ГИС')
  result = result.replace(/LPU/g, 'ЛПУ')
  result = result.replace(/MG/g, 'МГ')
  
  // Заменяем комбинации типа "sh", "ch" и т.д.
  const combos = ['sh', 'ch', 'zh', 'kh', 'ts', 'ya', 'yo', 'yu', 'ye']
  combos.forEach(combo => {
    const regex = new RegExp(combo, 'gi')
    result = result.replace(regex, match => {
      if (match === match.toUpperCase()) {
        return translitMap[combo.toUpperCase()] || match
      } else if (match[0] === match[0].toUpperCase()) {
        return translitMap[combo.charAt(0).toUpperCase() + combo.slice(1)] || match
      } else {
        return translitMap[combo] || match
      }
    })
  })
  
  // Затем заменяем одиночные буквы
  let cyrillicText = ''
  for (let i = 0; i < result.length; i++) {
    const char = result[i]
    const nextChar = result[i + 1]
    
    // Пропускаем уже обработанные сочетания
    if (i > 0 && translitMap[result[i - 1] + char]) {
      continue
    }
    
    // Пробуем найти сочетание двух символов
    if (nextChar && translitMap[char.toLowerCase() + nextChar.toLowerCase()]) {
      const combo = char + nextChar
      const lowerCombo = combo.toLowerCase()
      
      if (combo === combo.toUpperCase()) {
        cyrillicText += translitMap[lowerCombo.toUpperCase()] || combo
      } else if (char === char.toUpperCase() && nextChar === nextChar.toLowerCase()) {
        cyrillicText += (translitMap[lowerCombo.charAt(0).toUpperCase() + lowerCombo.slice(1)] || combo)
      } else {
        cyrillicText += translitMap[lowerCombo] || combo
      }
      i++ // Пропускаем следующий символ, т.к. мы обработали два
    } else {
      // Одиночный символ
      cyrillicText += translitMap[char] || char
    }
  }
  
  return cyrillicText
}

// Загрузка точек из БД
async function loadPointsFromDB() {
  loading.value = true
  error.value = ''
  
  try {
    console.log('Начало загрузки точек из БД...')
    
    // Загружаем реальные данные из БД
    const response = await apiService.getPointsFromDatabase()
    
    if (response && response.points && response.points.length > 0) {
      // Преобразуем данные из БД в нужный формат
      pointsList.value = response.points.map(point => ({
        value: point.point_id,
        label: point.label,
        point_id: point.point_id,
        point_name: point.point_name, // "GIS-1 Babaevo, Sheksninskoe LPU MG"
        lpu_name: point.lpu_name,     // "Sheksninskoe LPU MG"
        gis_name: point.gis_name,     // "GIS-1 Babaevo"
        dew_point_id: point.dew_point_id,
        gas_flow_id: point.gas_flow_id
      }))
      
      console.log(`Загружено ${pointsList.value.length} точек из БД`)
      
      // Проверяем уникальность LPU
      const uniqueLpus = [...new Set(pointsList.value.map(p => p.lpu_name))]
      console.log('Уникальные LPU:', uniqueLpus)
      
    } else {
      pointsList.value = []
      error.value = 'База данных не содержит точек замера'
    }
    
  } catch (err) {
    error.value = 'Не удалось загрузить точки из базы данных'
    console.error('Ошибка загрузки точек:', err)
    
    pointsList.value = []
  } finally {
    loading.value = false
  }
}

// Автоматическая загрузка при монтировании компонента
onMounted(() => {
  loadPointsFromDB()
})

// Получаем уникальные ЛПУ из загруженных точек
const lpuOptions = computed(() => {
  if (pointsList.value.length === 0) return []
  
  const lpus = new Set()
  pointsList.value.forEach(point => {
    if (point.lpu_name) {
      lpus.add(point.lpu_name)
    }
  })
  
  // Создаем массив опций с кириллическими названиями для отображения
  const options = Array.from(lpus).map(lpu => ({
    title: convertToCyrillic(lpu), // Кириллица для отображения
    value: lpu                      // Латинское название для фильтрации
  }))
  
  console.log('LPU опции:', options)
  return options
})

// Фильтрация точек по выбранному ЛПУ (используем оригинальные латинские названия)
const filteredPoints = computed(() => {
  let filtered = pointsList.value
  
  if (selectedLpuFilter.value) {
    filtered = filtered.filter(point => 
      point.lpu_name === selectedLpuFilter.value
    )
  }
  
  return filtered
})

function handleSelectionChange() {
  const sorted = [...selectedPoints.value].sort((a, b) => a - b)
  emit('update:modelValue', sorted)
}

watch(() => props.modelValue, (newValue) => {
  if (JSON.stringify(newValue) !== JSON.stringify(selectedPoints.value)) {
    selectedPoints.value = [...newValue]
  }
})

defineExpose({ 
  reloadPoints: loadPointsFromDB 
})
</script>

<style scoped>
.fill-height {
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* КОНТЕЙНЕР СПИСКА ТОЧЕК С ФИКСИРОВАННОЙ ВЫСОТОЙ И ВНУТРЕННИМ СКРОЛЛОМ */
.points-container-wrapper {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  position: relative;
}

/* ОСНОВНОЙ КОНТЕЙНЕР - ЗАНИМАЕТ ВСЕ ДОСТУПНОЕ ПРОСТРАНСТВО */
.points-container {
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

/* Стили для списка точек */
.points-container .v-list {
  height: 100%;
}

/* Стили для сообщений (загрузка, ошибка, начальное) */
.no-points-message,
.loading-message,
.error-message,
.initial-message {
  height: 100%;
  width: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  padding: 20px;
}

/* Адаптивность - сохраняем высоту контейнера на мобильных */
@media (max-width: 960px) {
  .points-container {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
  }
}

@media (max-width: 600px) {
  .points-container {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
  }
}
</style>