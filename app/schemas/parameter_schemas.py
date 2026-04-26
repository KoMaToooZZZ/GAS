from pydantic import BaseModel, Field
from typing import List

# Схема информации о параметре
class ParameterInfo(BaseModel):
    # Идентификатор параметра (обязательное поле)
    id: int = Field(
        ...,
        description="Идентификатор параметра"
    )
    # Название параметра (обязательное поле)
    name: str = Field(
        ...,
        description="Название параметра"
    )
    # Описание параметра (обязательное поле)
    description: str = Field(
        ...,
        description="Описание параметра"
    )
    # Единица измерения (обязательное поле)
    unit: str = Field(
        ...,
        description="Единица измерения"
    )
    # Выполняемые расчеты (опциональное поле)
    calculations: str | None = Field(
        None,
        description="Выполняемые расчеты"
    )
# Схема информации о точке замера
class PointInfo(BaseModel):
    # ID точки (обязательное поле)
    point_id: int = Field(
        ...,
        description="ID точки"
    )
    # Название точки (обязательное поле)
    point_name: str = Field(
        ...,
        description="Название точки"
    )
    # Название ЛПУ (обязательное поле)
    lpu_name: str = Field(
        ...,
        description="Название ЛПУ"
    )
    # Название ГИС (обязательное поле)
    gis_name: str = Field(
        ...,
        description="Название ГИС"
    )
# Схема ответа API с информацией о параметрах точки замера
class ParameterResponse(BaseModel):
    # Список параметров точки: ТТР и расход газа (обязательное поле)
    parameters: List[ParameterInfo] = Field(
        ...,
        description="Список параметров точки (ТТР и расход газа)"
    )
    # Информация о выбранной точке замера (обязательное поле)
    point_info: PointInfo = Field(
        ...,
        description="Информация о выбранной точке замера"
    )