from typing import Optional
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Query, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
import pandas as pd

from app.services.data_service import data_service
from app.services.database_service import database_service
from app.core.database import get_db
from app.schemas.parameter_schemas import ParameterResponse, ParameterInfo, PointInfo
from app.schemas.data_schemas import DataResponse, RequestInfo, DataPoint, Statistics

# Создание роутера API для группировки связанных эндпоинтов
router = APIRouter()


# Эндпоинт для получения информации о параметрах точки замера
# Возвращает ID параметров ТТР и расхода газа, а также метаданные точки
@router.get("/parameters", response_model=ParameterResponse)
async def get_parameters_info(
    # ID точки замера, обязательный параметр запроса
    point_id: int = Query(..., description="ID точки замера из базы данных"),
    # Сессия БД, автоматически внедряется FastAPI через dependency injection
    db: AsyncSession = Depends(get_db)
) -> ParameterResponse:
    # Получение данных о точке из базы данных
    point_data = await database_service.get_point_parameters(db, point_id)
    
    # Проверка существования точки
    if not point_data:
        raise HTTPException(
            status_code=404,
            detail=f"Точка с ID {point_id} не найдена в базе данных"
        )
    
    # Формирование информации о точке
    point_info = PointInfo(
        point_id=point_data["point_id"],
        point_name=point_data.get("point_name", f"Точка {point_id}"),
        lpu_name=point_data.get("lpu_name", ""),
        gis_name=point_data.get("gis_name", "")
    )
    
    # Создание списка параметров точки (ТТР и расход газа)
    parameters_list = [
        ParameterInfo(
            id=point_data["dew_point_id"],
            name="Температура точки росы",
            description=f"{point_info.lpu_name} | {point_info.gis_name} | Температура точки росы",
            unit="°C",
            calculations="Влагосодержание (мг/м³)"
        ),
        ParameterInfo(
            id=point_data["gas_flow_id"],
            name="Расход газа",
            description=f"{point_info.lpu_name} | {point_info.gis_name} | Расход газа",
            unit="м³/ч",
            calculations=None
        )
    ]
    
    # Возврат ответа (без формулы расчёта)
    return ParameterResponse(
        parameters=parameters_list,
        point_info=point_info
    )


# Основной эндпоинт для получения измеренных и расчётных данных
# Включает расчёт влагосодержания, нормативов ОСТ и кэширование в БД
@router.get("/data/combined-with-calculations", response_model=DataResponse)
async def get_combined_data_with_calculations(
    # Начало временного периода, обязательный параметр
    start_time: datetime = Query(..., description="Начало периода. Пример: 2022-12-20T00:00:00"),
    # Конец временного периода, обязательный параметр
    end_time: datetime = Query(..., description="Конец периода. Пример: 2022-12-20T23:00:00"),
    # Шаг агрегации данных (час, 10 минут, день)
    aggregation: str = Query("STEP_1H", description="Шаг агрегации: STEP_1H, STEP_10M, STEP_1D"),
    # ID точки замера, обязательный параметр
    point_id: int = Query(..., description="ID точки замера из базы данных"),
    # Ограничение количества записей, опционально для тестирования
    limit: Optional[int] = Query(None, description="Лимит записей (для тестирования)"),
    # Сессия БД, автоматически внедряется FastAPI
    db: AsyncSession = Depends(get_db)
) -> DataResponse:
    try:
        # Получение информации о точке и её параметрах
        point_data = await database_service.get_point_parameters(db, point_id)
        
        if not point_data:
            raise HTTPException(
                status_code=400, 
                detail=f"Точка {point_id} не найдена в базе данных"
            )
        
        # Извлечение необходимых данных о точке
        dew_point_id = point_data["dew_point_id"]
        gas_flow_id = point_data["gas_flow_id"]
        point_name = point_data.get("point_name", f"Точка {point_id}")
        lpu_name = point_data.get("lpu_name", "")
        gis_name = point_data.get("gis_name", "")
        
        # Нормализация времени к Moscow Time (UTC+3)
        moscow_tz = timezone(timedelta(hours=3))
        
        if start_time.tzinfo is None:
            start_time = start_time.replace(tzinfo=moscow_tz)
        if end_time.tzinfo is None:
            end_time = end_time.replace(tzinfo=moscow_tz)
        
        start_time_moscow = start_time.astimezone(moscow_tz)
        end_time_moscow = end_time.astimezone(moscow_tz)
        
        # Получение данных через сервис (с кэшированием, расчётами и сохранением)
        df = await data_service.get_combined_data_with_calculations(
            point_id,
            start_time_moscow,
            end_time_moscow,
            aggregation,
            dew_point_id,
            gas_flow_id,
            db
        )
        
        # Обработка случая отсутствия данных
        if df.empty:
            return prepare_empty_response(
                start_time, end_time, aggregation, limit, point_id, 
                point_name, lpu_name, gis_name, "Нет данных за указанный период"
            )
        
        # Применение лимита записей если указан
        if limit and limit > 0:
            df = df.head(limit)
        
        # Формирование данных для графика с защитой от дубликатов по времени
        chart_data = []
        seen_times = set()
        
        for _, row in df.iterrows():
            time_value = row['momentBeginInterval']
            
            if time_value in seen_times:
                continue
            seen_times.add(time_value)
            
            # Создание объекта точки данных со всеми рассчитанными параметрами
            point = DataPoint(
                time=time_value,
                dew_point=row.get('dew_point'),
                moisture_content=row.get('moisture_content'),
                gas_flow=row.get('gas_flow'),
                moisture_content_ost=row.get('moisture_content_ost'),
                moisture_difference=row.get('moisture_difference'),
                water_mass=row.get('water_mass'),
                dew_point_ost=row.get('dew_point_ost'),
                season=row.get('season')
            )
            chart_data.append(point)
        
        # Расчёт статистических показателей
        stats = calculate_statistics(df)
        
        # Определение источника данных для информационного сообщения
        data_source = "кэша" if hasattr(df, '_from_cache') else "GraphQL"
        
        # Формирование и возврат полного ответа
        return DataResponse(
            success=True,
            request=RequestInfo(
                start_time=start_time_moscow.isoformat(),
                end_time=end_time_moscow.isoformat(),
                aggregation=aggregation,
                limit=limit,
                point_id=point_id,
                point_name=point_name
            ),
            count=len(chart_data),
            data=chart_data,
            statistics=stats,
            units={
                "dew_point": "°C",
                "moisture_content": "мг/м³",
                "gas_flow": "м³/ч",
                "moisture_content_ost": "мг/м³",
                "moisture_difference": "мг/м³",
                "water_mass": "кг",
                "dew_point_ost": "°C"
            },
            message=f"Данные из {data_source} ({len(chart_data)} уникальных точек)",
            description=f"Данные для {lpu_name} | {gis_name} | {point_name}"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка получения данных: {str(e)}")


# Вспомогательная функция для расчёта статистики по DataFrame
def calculate_statistics(df: pd.DataFrame) -> dict:
    stats = {}
    
    # Статистика для температуры точки росы
    if 'dew_point' in df.columns:
        dew_values = df['dew_point'].dropna()
        if not dew_values.empty:
            stats['dew_point'] = Statistics(
                mean=float(dew_values.mean()),
                min=float(dew_values.min()),
                max=float(dew_values.max()),
                unit="°C"
            )
    
    # Статистика для фактического влагосодержания
    if 'moisture_content' in df.columns:
        moisture_values = df['moisture_content'].dropna()
        if not moisture_values.empty:
            stats['moisture_content'] = Statistics(
                mean=float(moisture_values.mean()),
                min=float(moisture_values.min()),
                max=float(moisture_values.max()),
                unit="мг/м³"
            )
    
    # Статистика для нормативного влагосодержания по ОСТ
    if 'moisture_content_ost' in df.columns:
        moisture_ost_values = df['moisture_content_ost'].dropna()
        if not moisture_ost_values.empty:
            stats['moisture_content_ost'] = Statistics(
                mean=float(moisture_ost_values.mean()),
                min=float(moisture_ost_values.min()),
                max=float(moisture_ost_values.max()),
                unit="мг/м³"
            )
    
    # Статистика для разницы между фактическим и нормативным влагосодержанием
    if 'moisture_difference' in df.columns:
        diff_values = df['moisture_difference'].dropna()
        if not diff_values.empty:
            stats['moisture_difference'] = Statistics(
                mean=float(diff_values.mean()),
                min=float(diff_values.min()),
                max=float(diff_values.max()),
                unit="мг/м³"
            )
    
    # Статистика для массы воды в газе
    if 'water_mass' in df.columns:
        water_values = df['water_mass'].dropna()
        if not water_values.empty:
            stats['water_mass'] = Statistics(
                mean=float(water_values.mean()),
                min=float(water_values.min()),
                max=float(water_values.max()),
                unit="кг"
            )
    
    # Статистика для расхода газа (включая суммарный расход)
    if 'gas_flow' in df.columns:
        flow_values = df['gas_flow'].dropna()
        if not flow_values.empty:
            stats['gas_flow'] = Statistics(
                mean=float(flow_values.mean()),
                total=float(flow_values.sum()),
                min=float(flow_values.min()),
                max=float(flow_values.max()),
                unit="м³/ч"
            )
    
    return stats


# Вспомогательная функция для создания пустого ответа при отсутствии данных
def prepare_empty_response(
    start_time: datetime,
    end_time: datetime,
    aggregation: str,
    limit: Optional[int],
    point_id: int,
    point_name: str,
    lpu_name: str,
    gis_name: str,
    message: str
) -> DataResponse:
    # Нормализация времени к Moscow Time
    moscow_tz = timezone(timedelta(hours=3))
    
    if start_time.tzinfo is None:
        start_time = start_time.replace(tzinfo=moscow_tz)
    if end_time.tzinfo is None:
        end_time = end_time.replace(tzinfo=moscow_tz)
    
    start_time_moscow = start_time.astimezone(moscow_tz)
    end_time_moscow = end_time.astimezone(moscow_tz)
    
    # Возврат пустого ответа с сохранением структуры
    return DataResponse(
        success=True,
        request=RequestInfo(
            start_time=start_time_moscow.isoformat(),
            end_time=end_time_moscow.isoformat(),
            aggregation=aggregation,
            limit=limit,
            point_id=point_id,
            point_name=point_name
        ),
        count=0,
        data=[],
        statistics={},
        units={
            "dew_point": "°C",
            "moisture_content": "мг/м³",
            "gas_flow": "м³/ч",
            "moisture_content_ost": "мг/м³",
            "moisture_difference": "мг/м³",
            "water_mass": "кг",
            "dew_point_ost": "°C"
        },
        message=message,
        description=f"Данные для {lpu_name} | {gis_name} | {point_name}"
    )