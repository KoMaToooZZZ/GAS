import axios from 'axios'

const API_BASE = 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

apiClient.interceptors.response.use(
  response => response,
  error => {
    console.error('API Error:', error.response || error.message)
    return Promise.reject(error)
  }
)

export const apiService = {
  async getDataWithCalculations(params) {
    try {
      console.log('API запрос:', params)
      const response = await apiClient.get('/api/data/combined-with-calculations', { params })
      console.log('API ответ:', response.data)
      return response.data
    } catch (error) {
      console.error('API ошибка:', error)
      throw new Error(`Ошибка загрузки данных: ${error.message}`)
    }
  },

  async getParametersInfo(pointId) {
    try {
      const response = await apiClient.get('/api/parameters', {
        params: { point_id: pointId }
      })
      return response.data
    } catch (error) {
      throw new Error(`Ошибка загрузки параметров: ${error.message}`)
    }
  },

  async getPointsForSelection() {
    try {
      console.log('Запрос списка точек...')
      const response = await apiClient.get('/api/hierarchy/points/selection')
      console.log('Ответ списка точек:', response.data)
      return response.data
    } catch (error) {
      console.error('API ошибка загрузки точек:', error)
      throw new Error(`Ошибка загрузки списка точек: ${error.message}`)
    }
  },

  async getPointParameters(pointId) {
    try {
      const response = await apiClient.get(`/api/hierarchy/points/${pointId}/parameters`)
      return response.data
    } catch (error) {
      throw new Error(`Ошибка загрузки параметров точки: ${error.message}`)
    }
  },

  async checkConnection() {
    try {
      await apiClient.get('/health', { timeout: 5000 })
      return true
    } catch {
      return false
    }
  },

  async getApiInfo() {
    try {
      const response = await apiClient.get('/')
      return response.data
    } catch {
      return null
    }
  },

  // Получение точек из БД
  async getPointsFromDatabase() {
    try {
      console.log('Запрос точек из БД...')
      const response = await apiClient.get('/api/points')
      console.log('API ответ точек:', response.data)
      return response.data
    } catch (error) {
      console.error('API ошибка загрузки точек:', error)
      throw new Error(`Ошибка загрузки точек из базы данных: ${error.message}`)
    }
  },

  // ========== НОВЫЕ МЕТОДЫ ДЛЯ КАЛЬКУЛЯТОРА ==========

  /**
   * Рассчитать влагосодержание и массу воды в газе
   * @param {Object} data - { dew_point: число, gas_volume: число }
   * @returns {Promise<Object>} Результаты расчёта
   */
  async calculateMoisture(data) {
    try {
      console.log('Запрос на расчёт влагосодержания:', data)
      const response = await apiClient.post('/api/calculator/moisture', data)
      console.log('Ответ калькулятора:', response.data)
      return response.data
    } catch (error) {
      console.error('API ошибка калькулятора:', error)
      // Пробуем извлечь сообщение об ошибке из ответа сервера
      const errorMessage = error.response?.data?.detail || 
                          error.response?.data?.error || 
                          error.message
      throw new Error(`Ошибка расчёта влагосодержания: ${errorMessage}`)
    }
  },

  /**
   * Рассчитать параметры смеси газов
   * @param {Object} data - { streams: [{ dew_point: число, gas_volume: число }, ...] }
   * @returns {Promise<Object>} Результаты расчёта смеси
   */
  async calculateMixture(data) {
    try {
      console.log('Запрос на расчёт смеси газов:', data)
      const response = await apiClient.post('/api/calculator/mixture', data)
      console.log('Ответ калькулятора смеси:', response.data)
      return response.data
    } catch (error) {
      console.error('API ошибка калькулятора смеси:', error)
      const errorMessage = error.response?.data?.detail || 
                          error.response?.data?.error || 
                          error.message
      throw new Error(`Ошибка расчёта смеси: ${errorMessage}`)
    }
  },

  /**
   * Получить информацию о калькуляторе (формулы, ограничения)
   * @returns {Promise<Object>} Информация о калькуляторе
   */
  async getCalculatorInfo() {
    try {
      const response = await apiClient.get('/api/calculator/info')
      return response.data
    } catch (error) {
      console.error('API ошибка получения информации о калькуляторе:', error)
      throw new Error(`Ошибка получения информации: ${error.message}`)
    }
  },

  /**
   * Проверить доступность калькулятора
   * @returns {Promise<Object>} Статус калькулятора
   */
  async checkCalculatorHealth() {
    try {
      const response = await apiClient.get('/api/calculator/health')
      return response.data
    } catch (error) {
      console.error('API ошибка проверки здоровья калькулятора:', error)
      throw new Error(`Ошибка проверки калькулятора: ${error.message}`)
    }
  },

  // ========== НОВЫЙ МЕТОД ДЛЯ ЭКСПОРТА ОТЧЕТОВ ==========

  /**
   * Экспорт отчета в выбранном формате
   * @param {Object} data - { 
   *   format: 'xlsx'|'pdf'|'doc', 
   *   start_date: string, 
   *   end_date: string, 
   *   point_ids: number[], 
   *   title: string 
   * }
   * @returns {Promise<Object>} Информация об отчете
   */
  async exportReport(data) {
    try {
      console.log('Запрос на экспорт отчета:', data)
      const response = await apiClient.post('/api/reports/export', data)
      console.log('Ответ экспорта:', response.data)
      return response.data
    } catch (error) {
      console.error('API ошибка экспорта:', error)
      
      // Пробуем извлечь детальное сообщение об ошибке
      let errorMessage = ''
      
      if (error.response) {
        // Сервер ответил с ошибкой
        if (error.response.data?.detail) {
          errorMessage = error.response.data.detail
        } else if (error.response.data?.error) {
          errorMessage = error.response.data.error
        } else if (error.response.data?.message) {
          errorMessage = error.response.data.message
        } else {
          errorMessage = `HTTP ${error.response.status}: ${error.response.statusText}`
        }
      } else if (error.request) {
        // Запрос был сделан, но ответ не получен
        errorMessage = 'Сервер не отвечает. Проверьте подключение.'
      } else {
        // Ошибка настройки запроса
        errorMessage = error.message
      }
      
      throw new Error(`Ошибка экспорта отчета: ${errorMessage}`)
    }
  },

  /**
   * Скачать сгенерированный отчет
   * @param {string} filename - Имя файла отчета
   * @returns {Promise} Ответ с файлом
   */
  async downloadReport(filename) {
    try {
      console.log('Скачивание отчета:', filename)
      const response = await apiClient.get(`/api/reports/download/${filename}`, {
        responseType: 'blob' // Важно для скачивания файлов
      })
      return response.data
    } catch (error) {
      console.error('API ошибка скачивания:', error)
      const errorMessage = error.response?.data?.detail || 
                          error.response?.data?.error || 
                          error.message
      throw new Error(`Ошибка скачивания отчета: ${errorMessage}`)
    }
  },

  /**
   * Получить список доступных отчетов
   * @returns {Promise<Object>} Список отчетов
   */
  async getReportsList() {
    try {
      const response = await apiClient.get('/api/reports/list')
      return response.data
    } catch (error) {
      console.error('API ошибка получения списка отчетов:', error)
      throw new Error(`Ошибка получения списка отчетов: ${error.message}`)
    }
  },

  /**
   * Удалить отчет по ID
   * @param {string} reportId - ID отчета
   * @returns {Promise<Object>} Результат удаления
   */
  async deleteReport(reportId) {
    try {
      const response = await apiClient.delete(`/api/reports/${reportId}`)
      return response.data
    } catch (error) {
      console.error('API ошибка удаления отчета:', error)
      const errorMessage = error.response?.data?.detail || 
                          error.response?.data?.error || 
                          error.message
      throw new Error(`Ошибка удаления отчета: ${errorMessage}`)
    }
  },

  /**
   * Проверить доступность сервиса отчетов
   * @returns {Promise<boolean>} Статус доступности
   */
  async checkReportsHealth() {
    try {
      const response = await apiClient.get('/health')
      return response.data.endpoints_available?.reports === true
    } catch {
      return false
    }
  }
}