// src/services/points.service.js
import { apiService } from './api'

// Кэш для загруженных точек
let pointsCache = null

// Функция для конвертации латиницы в кириллицу
export function convertToCyrillic(text) {
  if (!text) return ''
  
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
    
    // Сочетания
    'sh': 'ш', 'ch': 'ч', 'zh': 'ж', 'kh': 'х', 'ts': 'ц',
    'ya': 'я', 'yo': 'ё', 'yu': 'ю', 'ye': 'е',
    'Sh': 'Ш', 'Ch': 'Ч', 'Zh': 'Ж', 'Kh': 'Х', 'Ts': 'Ц',
    'Ya': 'Я', 'Yo': 'Ё', 'Yu': 'Ю', 'Ye': 'Е',
    'SH': 'Ш', 'CH': 'Ч', 'ZH': 'Ж', 'KH': 'Х', 'TS': 'Ц',
    'YA': 'Я', 'YO': 'Ё', 'YU': 'Ю', 'YE': 'Е',
    
    // Специальные замены
    'GIS': 'ГИС',
    'LPU': 'ЛПУ',
    'MG': 'МГ'
  }
  
  let result = text
  
  // Заменяем специальные сочетания
  result = result.replace(/GIS/g, 'ГИС')
  result = result.replace(/LPU/g, 'ЛПУ')
  result = result.replace(/MG/g, 'МГ')
  
  // Заменяем комбинации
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
    
    if (i > 0 && translitMap[result[i - 1] + char]) {
      continue
    }
    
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
      i++
    } else {
      cyrillicText += translitMap[char] || char
    }
  }
  
  return cyrillicText
}

// Загрузка точек из БД
export async function loadPointsFromDB() {
  try {
    console.log('Загрузка точек из БД...')
    
    const response = await apiService.getPointsFromDatabase()
    
    if (response && response.points && response.points.length > 0) {
      // Обогащаем точки кириллическими названиями
      pointsCache = response.points.map(point => ({
        ...point,
        point_name_cyrillic: convertToCyrillic(point.point_name),
        lpu_name_cyrillic: convertToCyrillic(point.lpu_name),
        gis_name_cyrillic: convertToCyrillic(point.gis_name)
      }))
      
      return { points: pointsCache }
    } else {
      pointsCache = []
      return { points: [] }
    }
    
  } catch (error) {
    console.error('Ошибка загрузки точек:', error)
    pointsCache = null
    throw error
  }
}

// Получение информации о точке по ID
export function getPointInfo(pointId) {
  if (!pointsCache) {
    return null // Просто возвращаем null, если точки не загружены
  }
  
  const point = pointsCache.find(p => p.point_id === pointId)
  return point || null
}

// Получение всех точек для PointSelector
export function getAllPoints() {
  if (!pointsCache) {
    return []
  }
  
  return pointsCache.map(point => ({
    value: point.point_id,
    point_id: point.point_id,
    point_name: point.point_name,
    point_name_cyrillic: point.point_name_cyrillic,
    lpu_name: point.lpu_name,
    lpu_name_cyrillic: point.lpu_name_cyrillic,
    gis_name: point.gis_name,
    dew_point_id: point.dew_point_id,
    gas_flow_id: point.gas_flow_id
  }))
}

// Получение уникальных ЛПУ для фильтра
export function getAllLpuNames() {
  if (!pointsCache) {
    return []
  }
  
  const lpus = new Set()
  pointsCache.forEach(point => {
    if (point.lpu_name) {
      lpus.add(point.lpu_name)
    }
  })
  
  return Array.from(lpus).map(lpu => ({
    title: convertToCyrillic(lpu),
    value: lpu
  }))
}

// Получение кириллического названия точки
export function getPointNameCyrillic(pointId) {
  const point = getPointInfo(pointId)
  return point ? point.point_name_cyrillic : null
}

export default {
  convertToCyrillic,
  loadPointsFromDB,
  getPointInfo,
  getAllPoints,
  getAllLpuNames,
  getPointNameCyrillic
}