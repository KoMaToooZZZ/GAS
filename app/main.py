from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.graphql_client import graphql_client
from app.core.database import get_db
from app.services.database_service import database_service
from app.services.data_service import data_service
from app.api.endpoints import data, points, calculator, reports

# Настройка базовой конфигурации логирования
logging.basicConfig(level=logging.INFO)
# Создание логгера с именем текущего модуля
logger = logging.getLogger(__name__)

# Асинхронный контекстный менеджер жизненного цикла приложения
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Логирование информации о запуске приложения
    logger.info(f"Запуск приложения: {settings.PROJECT_NAME} версии {settings.VERSION}")
    # Логирование URL GraphQL API для отладки
    logger.info(f"GraphQL API URL: {settings.GRAPHQL_API_URL}")
    try:
        # Подключение к базе данных PostgreSQL через SQLAlchemy
        logger.info("Подключение к базе данных через SQLAlchemy...")
        # Метод connect создаёт таблицы если их не существует
        await database_service.connect()
        # Если метод connect() выполнился без исключений - подключение успешно
        logger.info("Подключение к базе данных установлено")
    except Exception as e:
        # Логирование ошибки подключения к БД
        logger.error(f"Ошибка подключения к базе данных: {e}")
    # Передача управления приложению (приложение готово к работе)
    yield
    # Логирование начала процесса остановки
    logger.info("Начало остановки приложения...")
    try:
        # Закрытие соединения с базой данных
        await database_service.close()
        logger.info("Соединения с базой данных закрыты")
    except Exception as e:
        logger.error(f"Ошибка при закрытии соединения с БД: {e}")
    
    try:
        # Закрытие соединения с GraphQL клиентом
        await graphql_client.close()
        logger.info("Соединение с GraphQL API закрыто")
    except Exception as e:
        logger.error(f"Ошибка при закрытии GraphQL клиента: {e}")
# Создание экземпляра FastAPI приложения с параметрами
app = FastAPI(
    title=settings.PROJECT_NAME,  # Название приложения для документации
    version=settings.VERSION,  # Версия API
    description="API для расчета влажности газа на основе данных GraphQL",  # Описание
    docs_url="/docs",  # URL для автоматической документации Swagger UI
    redoc_url="/redoc",  # URL для альтернативной документации ReDoc
    openapi_url="/openapi.json",  # URL для получения OpenAPI схемы
    lifespan=lifespan  # Указываем функцию управления жизненным циклом
)
# Добавление middleware для обработки CORS
app.add_middleware(
    CORSMiddleware,  # Класс middleware для CORS
    allow_origins=["*"],  # Разрешаем запросы со всех источников (для разработки)
    allow_credentials=True,  # Разрешаем отправку учетных данных (cookies, auth headers)
    allow_methods=["*"],  # Разрешаем все HTTP методы (GET, POST, PUT, DELETE и т.д.)
    allow_headers=["*"],  # Разрешаем все заголовки
)
# Обработчик GET запросов к корневому пути
@app.get("/")
async def root():
    return {
        "app": settings.PROJECT_NAME,  # Название приложения
        "version": settings.VERSION,  # Версия приложения
        "description": "API для расчета влажности газа",  # Краткое описание
        "note": "Для работы требуется указать point_id точки замера",  # Важное примечание
        "endpoints": {  # Словарь доступных эндпоинтов
            "health": "/health",  # Проверка состояния приложения
            "points": "/api/points",  # Получение списка точек замера
            "parameters": "/api/parameters?point_id=1001",  # Получение параметров точки
            "data": "/api/data/combined-with-calculations?point_id=1001&start_time=...&end_time=...",
            "calculator": "/api/calculator/moisture (POST)",  # Калькулятор
            "reports": "/api/reports/export (POST)"  # Экспорт отчетов
        },
        "available_points": "GET /api/points",  # Подсказка как получить точки
        "graphql_source": settings.GRAPHQL_API_URL,  # Источник исходных данных
        "database": "PostgreSQL + SQLAlchemy (ORM)"  # Информация о технологии БД
    }
# Эндпоинт для проверки готовности приложения
@app.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    # Проверка подключения к GraphQL API
    graphql_connected = await data_service.test_connection()
    # Проверка подключения к базе данных
    try:
        # Получение точек из БД через SQLAlchemy
        points = await database_service.get_all_points(db)
        points_count = len(points)
        db_connected = True
    except Exception as e:
        # Если произошла ошибка - БД недоступна
        points_count = 0
        db_connected = False
        logger.error(f"Ошибка при проверке подключения к БД: {e}")
    # Формирование ответа со статусом готовности
    return {
        "status": "healthy" if graphql_connected and db_connected else "degraded",  # Общий статус
        "service": settings.PROJECT_NAME,  # Название сервиса
        "graphql_connected": graphql_connected,  # Статус подключения к GraphQL
        "database_connected": db_connected,  # Статус подключения к нашей БД
        "points_count": points_count,  # Количество точек в базе данных
        "endpoints_available": {  # Доступность функциональных блоков
            "data": graphql_connected,  # Работа с данными зависит от GraphQL
            "points": db_connected,  # Работа с точками зависит от нашей БД
            "calculator": True,  # Калькулятор всегда доступен (не зависит от внешних систем)
            "reports": db_connected  # Отчеты от нашей БД
        }
    }
# Подключение роутерв для работы с данными
app.include_router(
    data.router,  # Роутер из модуля data (обработка запросов данных)
    prefix="/api",  # Префикс для всех путей этого роутера
    tags=["data"]  # Группировка в документации OpenAPI
)
# Подключение роутера для работы с точками замера
app.include_router(
    points.router,  # Роутер из модуля points
    prefix="/api",  # Префикс для всех путей этого роутера
    tags=["points"]  # Группировка в документации OpenAPI
)
# Подключение роутера для работы с калькулятором
app.include_router(
    calculator.router,  # Роутер из модуля calculator
    prefix="/api",  # Префикс для всех путей этого роутера
    tags=["calculator"]  # Группировка в документации OpenAPI
)
# Подключение роутера для работы с отчетами (НОВЫЙ РОУТЕР)
app.include_router(
    reports.router,  # Роутер из нового модуля reports
    prefix="/api",  # Префикс для всех путей этого роутера
    tags=["reports"]  # Группировка в документации OpenAPI
)
# Глобальный обработчик исключений
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    # Логирование ошибки с полной трассировкой стека
    logger.error(f"Необработанная ошибка: {exc}", exc_info=True)
    # Возврат стандартизированного ответа об ошибке
    return {
        "success": False,  # Флаг неуспешного выполнения
        "error": str(exc),  # Текст исключения
        "detail": "Внутренняя ошибка сервера",  # Сообщение для клиента
        "request_path": request.url.path  # Путь запроса для отладки
    }