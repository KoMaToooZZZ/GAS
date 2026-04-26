from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# Схема запроса на экспорт отчёта
class ExportRequest(BaseModel):
    format: str = Field(..., description="Формат отчета: 'xlsx', 'pdf' или 'doc'")
    start_date: datetime = Field(..., description="Начало периода")
    end_date: datetime = Field(..., description="Конец периода")
    point_ids: List[int] = Field(..., description="Список ID точек")
    # Можно добавить дополнительные параметры:
    title: Optional[str] = Field(None, description="Название отчета")
    include_charts: Optional[bool] = Field(True, description="Включать ли графики (для PDF)")
    language: Optional[str] = Field("ru", description="Язык отчета")

# Схема ответа на запрос экспорта    
class ExportResponse(BaseModel):
    success: bool = Field(..., description="Успешность выполнения")
    report_id: Optional[str] = Field(None, description="ID сгенерированного отчета")
    download_url: Optional[str] = Field(None, description="URL для скачивания отчета")
    file_size: Optional[int] = Field(None, description="Размер файла в байтах")
    message: str = Field(..., description="Сообщение о результате")
    filename: Optional[str] = Field(None, description="Имя файла для скачивания")

# Схема информации о сгенерированном отчёте
class ReportInfo(BaseModel):
    id: str = Field(..., description="Уникальный ID отчета")
    format: str = Field(..., description="Формат файла")
    created_at: datetime = Field(..., description="Время создания")
    point_count: int = Field(..., description="Количество точек в отчете")
    period_start: datetime = Field(..., description="Начало периода")
    period_end: datetime = Field(..., description="Конец периода")
    file_size: int = Field(..., description="Размер файла")
    download_url: str = Field(..., description="URL для скачивания")