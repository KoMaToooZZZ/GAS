# app/schemas/data_schemas.py
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional, Dict, Any

# Схема точки данных для графика
class DataPoint(BaseModel):
    # Временная метка измерения (обязательное поле)
    time: datetime = Field(
        ...,
        description="Временная метка измерения"
    )
    # Температура точки росы в °C (опционально)
    dew_point: Optional[float] = Field(
        None,
        description="Температура точки росы (°C)"
    )
    # Влагосодержание газа в мг/м³ (опционально)
    moisture_content: Optional[float] = Field(
        None,
        description="Влагосодержание (мг/м³)"
    )
    # Расход газа в м³/ч (опционально)
    gas_flow: Optional[float] = Field(
        None,
        description="Расход газа (м³/ч)"
    )
    # Нормативное влагосодержание по ОСТ СТО Газпром 089-2010 в мг/м³ (опционально)
    moisture_content_ost: Optional[float] = Field(
        None,
        description="Нормативное влагосодержание по ОСТ СТО Газпром 089-2010 (мг/м³)"
    )
    # Разница между фактическим и нормативным влагосодержанием в мг/м³ (опционально)
    moisture_difference: Optional[float] = Field(
        None,
        description="Разница между фактическим и нормативным влагосодержанием (мг/м³)"
    )
    # Масса воды в указанном объёме газа в кг (опционально, None если нет данных о расходе)
    water_mass: Optional[float] = Field(
        None,
        description="Масса воды в указанном объёме газа (кг). None если нет данных о расходе"
    )
    # Нормативная температура точки росы по ОСТ в °C: -14°C (лето), -20°C (зима) (опционально)
    dew_point_ost: Optional[float] = Field(
        None,
        description="Нормативная температура точки росы по ОСТ (°C): -14°C (лето), -20°C (зима)"
    )
    # Сезон: 'summer' (15 апреля — 15 октября) или 'winter' (опционально)
    season: Optional[str] = Field(
        None,
        description="Сезон: 'summer' (15 апреля — 15 октября) или 'winter'"
    )
# Схема статистических показателей
class Statistics(BaseModel):
    # Среднее значение (опционально)
    mean: Optional[float] = Field(
        None,
        description="Среднее значение"
    )
    # Минимальное значение (опционально)
    min: Optional[float] = Field(
        None,
        description="Минимальное значение"
    )
    # Максимальное значение (опционально)
    max: Optional[float] = Field(
        None,
        description="Максимальное значение"
    )
    # Суммарное значение для расхода (опционально)
    total: Optional[float] = Field(
        None,
        description="Суммарное значение (для расхода)"
    )
    # Единица измерения (обязательное поле)
    unit: str = Field(
        ...,
        description="Единица измерения"
    )
# Схема информации о запросе
class RequestInfo(BaseModel):
    # Начало периода (обязательное поле)
    start_time: str = Field(
        ...,
        description="Начало периода"
    )
    # Конец периода (обязательное поле)
    end_time: str = Field(
        ...,
        description="Конец периода"
    )
    # Шаг агрегации (обязательное поле)
    aggregation: str = Field(
        ...,
        description="Шаг агрегации"
    )
    # Лимит записей (опционально)
    limit: Optional[int] = Field(
        None,
        description="Лимит записей"
    )
    # ID выбранной точки (опционально)
    point_id: Optional[int] = Field(
        None,
        description="ID выбранной точки"
    )
    # Название выбранной точки (опционально)
    point_name: Optional[str] = Field(
        None,
        description="Название выбранной точки"
    )
# Схема основного ответа с данными для графиков
class DataResponse(BaseModel):
    # Статус выполнения (обязательное поле)
    success: bool = Field(
        ...,
        description="Статус выполнения"
    )
    # Параметры запроса (обязательное поле)
    request: RequestInfo = Field(
        ...,
        description="Параметры запроса"
    )
    # Количество точек данных (обязательное поле)
    count: int = Field(
        ...,
        description="Количество точек данных"
    )
    # Массив точек для графика (обязательное поле)
    data: List[DataPoint] = Field(
        ...,
        description="Массив точек для графика"
    )
    # Статистика по параметрам
    statistics: Dict[str, Statistics] = Field(
        default_factory=dict,
        description="Статистика по параметрам"
    )
    # Единицы измерения параметров (обязательное поле)
    units: Dict[str, str] = Field(
        ...,
        description="Единицы измерения параметров"
    )
    # Сообщение при ошибке или отсутствии данных (опционально)
    message: Optional[str] = Field(
        None,
        description="Сообщение (при ошибке или отсутствии данных)"
    )
    # Описание ответа (обязательное поле)
    description: str = Field(
        ...,
        description="Описание ответа"
    )
# Экспорт основных компонентов для использования в других модулях
__all__ = [
    'DataPoint',
    'Statistics',
    'RequestInfo',
    'DataResponse'
]