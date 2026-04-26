# app/core/config.py
from pydantic_settings import BaseSettings
from pydantic import ValidationError


class Settings(BaseSettings):
    # Основные настройки приложения
    PROJECT_NAME: str = "GAS Humidity System"  # Название проекта для отображения в документации
    VERSION: str = "0.1.0"                     # Текущая версия API
    API_V1_STR: str = "/api/v1"                # Префикс для маршрутов API первой версии
    DEBUG: bool = True                         # Режим отладки: включает детальные сообщения об ошибках
    
    # Интеграция с внешним промышленным API
    GRAPHQL_API_URL: str = "http://localhost:8080/graphql"  # URL GraphQL API для получения данных о точках замера
    GRAPHQL_AUTH_TOKEN: str = ""                            # Токен аутентификации для доступа к GraphQL API
    
    # Подключение к PostgreSQL
    DB_HOST: str = "localhost"          # Хост базы данных
    DB_PORT: int = 5432                 # Порт PostgreSQL
    DB_NAME: str = "gas_humidity_db"    # Имя базы данных приложения
    DB_USER: str = "postgres"           # Пользователь для подключения к БД
    DB_PASSWORD: str = ""               # Пароль пользователя БД
    DB_POOL_MIN_SIZE: int = 1           # Минимальное количество соединений в пуле
    DB_POOL_MAX_SIZE: int = 10          # Максимальное количество соединений в пуле
    
    # Расширение TimescaleDB для работы с временными рядами
    TIMESCALE_ENABLED: bool = True            # Включение расширения TimescaleDB
    TIMESCALE_CHUNK_INTERVAL: str = "7 days"  # Интервал разбиения на чанки в гипертаблицах
    
    # Параметры вычислений
    CALCULATION_PRECISION: int = 6                  # Количество знаков после запятой в результатах расчетов
    VALID_DEW_POINT_RANGE: tuple = (-50, 50)        # Допустимый диапазон температуры точки росы в градусах
    
    # Кэширование данных в БД
    CACHE_ENABLED: bool = True     # Включение механизма кэширования
    CACHE_TTL_HOURS: int = 24      # Время жизни записей в кэше
    
    # Логирование
    LOG_LEVEL: str = "INFO"                                               # Уровень логирования: DEBUG, INFO, WARNING, ERROR
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"  # Формат сообщений в логах
    
    class Config:
        """Конфигурация загрузчика Pydantic."""
        env_file = ".env"            # Путь к файлу с переменными окружения
        env_file_encoding = "utf-8"  # Кодировка файла .env
        case_sensitive = True        # Учет регистра в именах переменных окружения


# Получение настроек приложения
def get_settings() -> Settings:
    try:
        # Создание экземпляра настроек с автоматической загрузкой из окружения
        return Settings()
    except ValidationError as e:
        # Критическая ошибка: настройки не прошли валидацию
        print(f"❌ Ошибка загрузки настроек: {e}")
        print("Проверьте файл .env или переменные окружения")
        raise SystemExit(1)


# Глобальный экземпляр настроек для использования во всех модулях приложения
settings = get_settings()