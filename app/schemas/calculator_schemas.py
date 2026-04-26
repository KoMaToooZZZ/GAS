from pydantic import BaseModel, Field, validator
from typing import Dict, Optional, List


# Схема запроса для калькулятора влагосодержания
class CalculatorRequest(BaseModel):
    # Температура точки росы в °C (обязательное поле)
    dew_point: float = Field(
        ...,
        ge=-50,
        le=50,
        description="Температура точки росы (°C) в диапазоне от -50 до 50"
    )
    
    # Объём газа в м³/ч (обязательное поле)
    gas_volume: float = Field(
        ...,
        gt=0,
        le=1_000_000,
        description="Объём газа (м³/ч) в диапазоне от 0 до 1 000 000"
    )
    
    # Валидация температуры точки росы с кастомным сообщением
    @validator('dew_point')
    def validate_dew_point_range(cls, v):
        if not -50 <= v <= 50:
            raise ValueError('Температура точки росы должна быть в диапазоне от -50 до 50 °C')
        return round(v, 3)  # Округляем до 3 знаков как в расчётах
    
    # Валидация объёма газа с кастомным сообщением
    @validator('gas_volume')
    def validate_gas_volume_positive(cls, v):
        if v <= 0:
            raise ValueError('Объём газа должен быть положительным числом')
        if v > 1_000_000:
            raise ValueError('Объём газа не должен превышать 1 000 000 м³/ч')
        return round(v, 3)  # Округляем до 3 знаков


# Схема результатов расчёта
class CalculatorResults(BaseModel):
    # Влагосодержание газа в мг/м³
    moisture_content: float = Field(
        ...,
        description="Влагосодержание газа (мг/м³)"
    )
    
    # Масса воды в указанном объёме газа в кг
    water_volume: float = Field(
        ...,
        description="Масса воды в указанном объёме газа (кг)"
    )


# Схема ответа калькулятора
class CalculatorResponse(BaseModel):
    # Флаг успешного выполнения расчёта
    success: bool = Field(
        True,
        description="Флаг успешного выполнения расчёта"
    )
    
    # Входные данные (проверенные и округлённые)
    input: CalculatorRequest = Field(
        ...,
        description="Входные данные (проверенные и округлённые)"
    )
    
    # Результаты расчётов
    results: CalculatorResults = Field(
        ...,
        description="Результаты расчётов"
    )
    
    # Единицы измерения всех величин
    units: Dict[str, str] = Field(
        default_factory=lambda: {
            "dew_point": "°C",
            "gas_volume": "м³/ч",
            "moisture_content": "мг/м³",
            "water_volume": "кг"
        },
        description="Единицы измерения всех величин"
    )
    
    # Дополнительное сообщение
    message: Optional[str] = Field(
        None,
        description="Дополнительное сообщение (например, предупреждение)"
    )


# Схема ответа при ошибке в калькуляторе
class CalculatorErrorResponse(BaseModel):
    # Флаг неуспешного выполнения
    success: bool = Field(
        False,
        description="Флаг неуспешного выполнения"
    )
    
    # Описание ошибки
    error: str = Field(
        ...,
        description="Описание ошибки"
    )
    
    # Детали ошибки
    details: Optional[Dict] = Field(
        None,
        description="Детали ошибки"
    )


# Схема одного потока газа в смеси
class GasStream(BaseModel):
    # Температура точки росы потока в °C
    dew_point: float = Field(
        ...,
        ge=-50,
        le=50,
        description="Температура точки росы потока (°C) в диапазоне от -50 до 50"
    )
    
    # Объём потока газа в м³/ч
    gas_volume: float = Field(
        ...,
        gt=0,
        le=1_000_000,
        description="Объём потока газа (м³/ч) в диапазоне от 0 до 1 000 000"
    )
    
    # Округление значений до 3 знаков после запятой
    @validator('dew_point', 'gas_volume')
    def round_values(cls, v):
        return round(v, 3)


# Схема запроса для расчёта смеси газов
class MixtureRequest(BaseModel):
    # Список потоков газа для смешивания (от 2 до 10)
    streams: List[GasStream] = Field(
        ...,
        min_items=2,
        max_items=10,
        description="Список потоков газа для смешивания (от 2 до 10)"
    )
    
    # Валидация количества потоков
    @validator('streams')
    def validate_streams_count(cls, v):
        if len(v) < 2:
            raise ValueError('Для смеси необходимо как минимум 2 потока газа')
        if len(v) > 10:
            raise ValueError('Максимальное количество потоков для смешивания - 10')
        return v


# Схема детального расчёта для одного потока в смеси
class StreamCalculation(BaseModel):
    # Температура точки росы потока в °C
    dew_point: float = Field(..., description="Температура точки росы потока (°C)")
    
    # Объём потока в м³/ч
    volume: float = Field(..., description="Объём потока (м³/ч)")
    
    # Влагосодержание потока в мг/м³
    moisture_content: float = Field(..., description="Влагосодержание потока (мг/м³)")
    
    # Масса воды в потоке в кг
    water_mass: float = Field(..., description="Масса воды в потоке (кг)")


# Схема ответа для расчёта смеси газов
class MixtureResponse(BaseModel):
    # Флаг успешного выполнения расчёта
    success: bool = Field(
        ...,
        description="Флаг успешного выполнения расчёта"
    )
    
    # Общий объём смеси газов в м³/ч
    total_volume: float = Field(
        ...,
        description="Общий объём смеси газов (м³/ч)"
    )
    
    # Средневзвешенное влагосодержание смеси в мг/м³
    mixture_moisture_content: float = Field(
        ...,
        description="Средневзвешенное влагосодержание смеси (мг/м³)"
    )
    
    # Общая масса воды в смеси газов в кг
    total_water_mass: float = Field(
        ...,
        description="Общая масса воды в смеси газов (кг)"
    )
    
    # Детальные расчёты для каждого потока
    streams_calculated: List[StreamCalculation] = Field(
        ...,
        description="Детальные расчёты для каждого потока"
    )
    
    # Единицы измерения всех величин
    units: Dict[str, str] = Field(
        default_factory=lambda: {
            "dew_point": "°C",
            "volume": "м³/ч",
            "moisture_content": "мг/м³",
            "water_mass": "кг",
            "total_volume": "м³/ч",
            "mixture_moisture_content": "мг/м³",
            "total_water_mass": "кг"
        },
        description="Единицы измерения всех величин"
    )
    
    # Дополнительное сообщение
    message: Optional[str] = Field(
        None,
        description="Дополнительное сообщение"
    )


# Экспорт основных компонентов для использования в других модулях
__all__ = [
    'CalculatorRequest',
    'CalculatorResults',
    'CalculatorResponse',
    'CalculatorErrorResponse',
    'GasStream',
    'MixtureRequest',
    'StreamCalculation',
    'MixtureResponse'
]