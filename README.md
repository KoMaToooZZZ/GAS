GAS Humidity System
Система для расчёта и мониторинга влагосодержания природного газа. Автоматизация расчётов температуры точки росы, влагосодержания, массы воды и сравнения с нормативами ОСТ СТО Газпром 089-2010.

Возможности:
Калькуляторы — влагосодержание и масса воды для одного потока или смеси газов (2–10 потоков)
Исторические данные — интеграция с GraphQL API, агрегация (час/10 мин/день), кэширование в PostgreSQL
Нормативы ОСТ — автоматическое определение сезона и сравнение с нормативами
Отчёты — экспорт в XLSX, PDF, DOC с поддержкой русского языка

Стек:
Компонент	Технология
Backend	Python 3.11+, FastAPI
База данных	PostgreSQL + TimescaleDB
ORM	SQLAlchemy 2.0 (async)
Данные	Pandas, NumPy
Отчёты	ReportLab, python-docx, openpyxl
HTTP клиент	httpx

Структура:
Backend(app/)
├── api/          # Эндпоинты (calculator, data, points, reports)
├── core/         # Конфиг, БД, GraphQL клиент
├── models/       # SQLAlchemy модели
├── schemas/      # Pydantic схемы
├── services/     # Бизнес-логика (расчёты, данные, отчёты)
└── main.py       # Точка входа

Frontend(src/)
├── components/   # Vue компоненты
│   ├── Calculator.vue
│   ├── Monitoring.vue
│   ├── Reports.vue
│   ├── MoistureChart.vue
│   └── DataTable.vue
├── pages/        # Страницы (Home, Monitoring, Calculator, Reports)
├── services/     # API клиент, форматирование, точки
├── plugins/      # Vuetify
├── router/       # Vue Router
└── styles/       # Глобальные стили

Быстрый старт:
Backend
# 1. Клонирование
git clone https://github.com/yourusername/gas-humidity-system.git
cd gas-humidity-system
# 2. Виртуальное окружение
python -m venv venv
source venv/bin/activate  # или venv\Scripts\activate
# 3. Зависимости
pip install -r requirements.txt
# 4. .env файл
cp .env.example .env
# 5. Запуск
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
Документация API: http://localhost:8000/docs

Frontend
# 1. Переход в папку frontend
cd frontend
# 2. Установка зависимостей
npm install
# 3. Запуск
npm run dev

Backend API: http://localhost:8000/docs
Frontend: http://localhost:5173

Основные API:
Метод	Эндпоинт	Описание
POST	/api/v1/calculator/moisture	Расчёт для одного потока
POST	/api/v1/calculator/mixture	Расчёт смеси газов
GET	/api/v1/data/combined-with-calculations	Данные с расчётами
GET	/api/v1/points	Список точек замера
POST	/api/reports/export	Генерация отчёта
Формулы:
Влагосодержание:
w = (exp(1.5435 + 0.07374·T - 0.000307·T²) · 1.033) / 40 + exp(-3.1716 + 0.05355·T - 0.000201·T²)
Масса воды: M = (w · V) / 1 000 000
Смесь: W_mix = Σ(W_i · V_i) / ΣV_i
Нормативы ОСТ: лето — -14°C, зима — -20°C

База данных:
measurement_points
Поле	       | Описание
point_id	   | Уникальный ID (PK)
point_name	 | Название точки
dew_point_id | ID параметра ТТР в GraphQL API
gas_flow_id	 | ID параметра расхода в GraphQL API
humidity_calculations
Поле	               | Описание
time	               | Время (Moscow Time)
point_id	           | ID точки (FK)
moisture_content	   | Влагосодержание (мг/м³)
moisture_content_ost | Норматив по ОСТ (мг/м³)
water_mass	         | Масса воды (кг)
Переменные окружения:
Переменная	Описание
GRAPHQL_API_URL	            | URL GraphQL API
DB_HOST / DB_PORT / DB_NAME |	Параметры PostgreSQL
DB_USER / DB_PASSWORD	      | Учётные данные БД
CACHE_ENABLED	              | Включение кэша
CACHE_TTL_HOURS	            | Время жизни кэша (часы)
Лицензия:
MIT

Контакты:
grabovich.kostia@yandex.ru

Разработано для газовой промышленности
