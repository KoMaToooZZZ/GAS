from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.core.config import settings
from app.models import Base
import logging

# Создание логгера для этого модуля
logger = logging.getLogger(__name__)

# Формирование URL для подключения к PostgreSQL
SQLALCHEMY_DATABASE_URL = f"postgresql+asyncpg://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"

# Создание асинхронного движка SQLAlchemy
engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL,
    echo=False,  # Логирование SQL запросов отключено
    pool_size=settings.DB_POOL_MAX_SIZE,
    max_overflow=0,  # Запрет на создание дополнительных соединений сверх pool_size
    pool_pre_ping=True,  # Проверка соединения перед использованием
    pool_recycle=3600,  # Пересоздание соединений каждый час
)

# Создание фабрики асинхронных сессий
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Сохранение доступа к объектам после коммита
    autocommit=False,
    autoflush=False,
)


# Dependency для получения сессии БД в эндпоинтах FastAPI
async def get_db() -> AsyncSession:
    """
    Предоставляет асинхронную сессию БД через dependency injection.
    
    Yields:
        AsyncSession: Асинхронная сессия БД
        
    Example:
        @app.get("/items")
        async def read_items(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(Item))
            return result.scalars().all()
    """
    # Создание новой сессии
    async with AsyncSessionLocal() as session:
        try:
            # Передача сессии в эндпоинт
            yield session
            
            # Коммит при успешном выполнении запроса
            await session.commit()
            logger.debug("Транзакция успешно закоммичена")
            
        except Exception as e:
            # Откат транзакции при возникновении ошибки
            await session.rollback()
            logger.error(f"Ошибка в сессии БД: {e}")
            raise
        finally:
            # Закрытие сессии в любом случае
            await session.close()


# Функция для создания таблиц при первом запуске приложения
async def create_tables():
    """
    Создаёт все таблицы в базе данных.
    Для production рекомендуется использовать миграции Alembic.
    """
    logger.info("Создание таблиц в базе данных...")
    
    # Создание таблиц, определённых в моделях
    async with engine.begin() as conn:
        # Метод create_all создаёт только отсутствующие таблицы
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info("Таблицы успешно созданы")


# Функция для удаления таблиц (только для разработки и тестов)
async def drop_tables():
    """
    Удаляет все таблицы из базы данных.
    Использовать только для тестов и разработки!
    """
    logger.warning("УДАЛЕНИЕ ВСЕХ ТАБЛИЦ ИЗ БАЗЫ ДАННЫХ!")
    
    async with engine.begin() as conn:
        # Метод drop_all удаляет все таблицы
        await conn.run_sync(Base.metadata.drop_all)
    
    logger.warning("Все таблицы удалены")


# Экспорт основных компонентов для использования в других модулях
__all__ = [
    'engine',
    'AsyncSessionLocal', 
    'get_db',
    'create_tables',
    'drop_tables'
]