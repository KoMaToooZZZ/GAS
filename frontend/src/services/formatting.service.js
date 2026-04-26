export function formatNumber(value, decimals = 3) {
  if (value == null || isNaN(value)) return '—'
  return Number(value).toFixed(decimals)
}

/**
 * Форматирование даты и времени
 * @param {string} timeStr - Строка с датой/временем
 * @returns {string} Отформатированная дата/время или "—"
 */
export function formatDateTime(timeStr) {
  if (!timeStr) return '—'
  try {
    const date = new Date(timeStr)
    return date.toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false
    })
  } catch {
    return '—'
  }
}

/**
 * Форматирование даты (без времени)
 * @param {string} dateStr - Строка с датой
 * @returns {string} Отформатированная дата или "—"
 */
export function formatDate(dateStr) {
  if (!dateStr) return '—'
  try {
    const date = new Date(dateStr)
    return date.toLocaleDateString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric'
    })
  } catch {
    return '—'
  }
}

/**
 * Форматирование времени (без даты)
 * @param {string} timeStr - Строка с временем
 * @returns {string} Отформатированное время или "—"
 */
export function formatTimeOnly(timeStr) {
  if (!timeStr) return '—'
  try {
    const date = new Date(timeStr)
    return date.toLocaleTimeString('ru-RU', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: false
    })
  } catch {
    return '—'
  }
}

/**
 * Получение CSS класса для стилизации влагосодержания (VUETIFY КЛАССЫ)
 * @param {number} moisture - Значение влагосодержания
 * @returns {string} CSS класс Vuetify
 */
export function getMoistureClass(moisture) {
  if (moisture == null) return ''
  if (moisture > 200) return 'text-red font-weight-bold'
  if (moisture > 150) return 'text-orange-darken-1'
  return 'text-green-darken-1'
}

/**
 * Форматирование значения с единицей измерения
 * @param {number} value - Значение
 * @param {string} unit - Единица измерения
 * @param {number} decimals - Знаков после запятой
 * @returns {string} Отформатированная строка
 */
export function formatWithUnit(value, unit, decimals = 3) {
  const formatted = formatNumber(value, decimals)
  return formatted === '—' ? '—' : `${formatted} ${unit}`
}

export default {
  formatNumber,
  formatDateTime,
  formatDate,
  formatTimeOnly,
  getMoistureClass,
  formatWithUnit
}