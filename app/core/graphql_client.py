import httpx
from typing import Dict, Any, Optional
import logging
import re
from datetime import datetime, timezone, timedelta
from app.core.config import settings

# Создание логгера для этого модуля
logger = logging.getLogger(__name__)

class GraphQLClient:
    # Инициализация клиента с настройками подключения
    def __init__(self):
        # URL GraphQL API из конфигурации
        self.url = settings.GRAPHQL_API_URL
        # Токен авторизации из конфигурации
        self.auth_token = settings.GRAPHQL_AUTH_TOKEN
        # Асинхронный HTTP-клиент с таймаутом 30 секунд
        self.client = httpx.AsyncClient(timeout=30.0)
    
    # Выполнение GraphQL запроса с переменными
    async def execute_query(
        self,
        query: str,
        variables: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        # Формирование заголовков запроса
        headers = {"Content-Type": "application/json"}
        
        # Добавление токена авторизации при его наличии
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        
        # Формирование тела запроса
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        
        try:
            # Отправка запроса к GraphQL API
            logger.info(f"Отправка GraphQL запроса на {self.url}")
            response = await self.client.post(
                self.url,
                json=payload,
                headers=headers
            )
            # Проверка HTTP-статуса ответа
            response.raise_for_status()
            data = response.json()
            
            # Проверка наличия ошибок GraphQL в ответе
            if "errors" in data:
                logger.error(f"GraphQL ошибки: {data['errors']}")
                raise Exception(f"GraphQL ошибка: {data['errors']}")
            
            # Преобразование строковых timestamp в объекты datetime с Moscow Time
            result = self._convert_timestamps(data.get("data", {}))
            return result
            
        except httpx.TimeoutException:
            # Обработка таймаута запроса
            logger.error("Таймаут GraphQL запроса")
            raise Exception("Таймаут запроса")
        except Exception as e:
            # Обработка прочих ошибок
            logger.error(f"Ошибка GraphQL запроса: {e}")
            raise
    
    # Рекурсивное преобразование timestamp-строк в datetime объекты
    def _convert_timestamps(self, data: Any) -> Any:
        # Обработка словарей
        if isinstance(data, dict):
            return {key: self._convert_timestamps(value) for key, value in data.items()}
        # Обработка списков
        elif isinstance(data, list):
            return [self._convert_timestamps(item) for item in data]
        # Преобразование строк, похожих на timestamp
        elif isinstance(data, str) and self._looks_like_timestamp(data):
            return self._parse_timestamp(data)
        else:
            return data
    
    # Проверка строки на соответствие формату timestamp
    def _looks_like_timestamp(self, s: str) -> bool:
        # Шаблоны распространённых форматов timestamp
        timestamp_patterns = [
            r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}',
            r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\.\d{3}',
            r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{4}',
            r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}',
            r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}[+-]\d{4}'
        ]
        
        # Проверка соответствия строки хотя бы одному шаблону
        return any(re.match(pattern, s) for pattern in timestamp_patterns)
    
    # Парсинг timestamp-строки в datetime объект с Moscow Time
    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        try:
            # Замена пробела на T для приведения к ISO формату
            iso_str = timestamp_str.replace(' ', 'T')
            
            # Нормализация временной зоны формата +0300 в +03:00
            if '+' in iso_str and ':' not in iso_str.split('+')[1]:
                parts = iso_str.split('+')
                if len(parts) == 2:
                    time_part = parts[0]
                    tz_part = parts[1]
                    if len(tz_part) == 4:  # +0300
                        tz_formatted = f"{tz_part[:2]}:{tz_part[2:]}"
                        iso_str = time_part + '+' + tz_formatted
            # Нормализация отрицательной временной зоны формата -0500 в -05:00
            elif '-' in iso_str and len(iso_str.split('-')[-1]) > 2:
                parts = iso_str.rsplit('-', 1)
                if len(parts) == 2:
                    time_part = parts[0]
                    tz_part = parts[1]
                    if len(tz_part) == 4:  # -0500
                        tz_formatted = f"-{tz_part[:2]}:{tz_part[2:]}"
                        iso_str = time_part + tz_formatted
            
            # Парсинг строки в объект datetime
            dt = datetime.fromisoformat(iso_str)
            
            # Добавление Moscow Time, если временная зона не указана
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone(timedelta(hours=3)))
            
            # Возврат datetime с установленной временной зоной
            return dt
            
        except Exception as e:
            # Возврат исходной строки при ошибке парсинга
            logger.warning(f"Не удалось распарсить timestamp '{timestamp_str}': {e}")
            return timestamp_str
    
    # Закрытие HTTP-клиента
    async def close(self):
        await self.client.aclose()


# Создание глобального экземпляра клиента
graphql_client = GraphQLClient()