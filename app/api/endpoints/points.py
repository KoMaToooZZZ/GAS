import logging
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.database_service import database_service
from app.core.database import get_db

logger = logging.getLogger(__name__)

# Создаём роутер с префиксом /points для группировки всех эндпоинтов работы с точками
router = APIRouter(prefix="/points", tags=["points"])


# Эндпоинт: получение списка всех точек замера для выпадающего списка на фронтенде
@router.get("/")
async def get_all_points(
    db: AsyncSession = Depends(get_db)  # Асинхронная сессия БД, внедряется через Depends
) -> dict:
    try:
        # Получаем все точки через сервисный слой, который инкапсулирует логику доступа к данным
        points = await database_service.get_all_points(db)
        
        logger.info(f"Получено {len(points)} точек из базы данных")
        
        # Форматируем каждую точку для удобного отображения в UI-компоненте select
        formatted_points = []
        for point in points:
            formatted_points.append({
                "value": point["point_id"],
                "label": f"{point['lpu_name']} | {point['gis_name']} | {point['point_name']}",
                "point_id": point["point_id"],
                "point_name": point["point_name"],
                "lpu_name": point["lpu_name"],
                "gis_name": point["gis_name"],
                "dew_point_id": point["dew_point_id"],
                "gas_flow_id": point["gas_flow_id"]
            })
        
        return {"points": formatted_points}
        
    except Exception as e:
        logger.error(f"Ошибка при получении списка точек: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка сервера при получении списка точек: {str(e)}"
        )


# Эндпоинт: получение детальной информации о конкретной точке, включая метаданные параметров
@router.get("/{point_id}")
async def get_point_details(
    point_id: int,              # Идентификатор точки замера из пути URL
    db: AsyncSession = Depends(get_db)  # Асинхронная сессия БД
) -> dict:
    try:
        # Сервис извлекает из БД все параметры, связанные с точкой
        point_data = await database_service.get_point_parameters(db, point_id)
        
        if not point_data:
            raise HTTPException(
                status_code=404,
                detail=f"Точка с ID {point_id} не найдена"
            )
        
        # Формируем структурированный ответ с метаданными для фронтенда
        response = {
            "point_id": point_data["point_id"],
            "point_name": point_data["point_name"],
            "lpu_name": point_data["lpu_name"],
            "gis_name": point_data["gis_name"],
            "parameters": {
                "dew_point": {
                    "id": point_data["dew_point_id"],
                    "name": "Температура точки росы",
                    "unit": "°C",
                    "description": f"Температура точки росы для {point_data['point_name']}"
                },
                "gas_flow": {
                    "id": point_data["gas_flow_id"],
                    "name": "Расход газа",
                    "unit": "м³/ч",
                    "description": f"Расход газа для {point_data['point_name']}"
                }
            }
        }
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при получении информации о точке {point_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка сервера при получении информации о точке: {str(e)}"
        )


# Эндпоинт: получение только идентификаторов параметров для выполнения GraphQL запросов
@router.get("/{point_id}/parameters")
async def get_point_parameters(
    point_id: int,              # Идентификатор точки замера
    db: AsyncSession = Depends(get_db)  # Асинхронная сессия БД
) -> dict:
    try:
        # Повторно используем тот же сервис, что и для детальной информации
        point_data = await database_service.get_point_parameters(db, point_id)
        
        if not point_data:
            raise HTTPException(
                status_code=404,
                detail=f"Точка с ID {point_id} не найдена"
            )
        
        # Валидация: оба параметра должны существовать для корректной работы системы
        if not point_data.get("dew_point_id") or not point_data.get("gas_flow_id"):
            raise HTTPException(
                status_code=400,
                detail=f"Точка {point_id} не содержит оба обязательных параметра"
            )
        
        # Возвращаем минимально необходимый набор данных для GraphQL-клиента
        return {
            "point_id": point_data["point_id"],
            "point_name": point_data["point_name"],
            "dew_point_id": point_data["dew_point_id"],
            "gas_flow_id": point_data["gas_flow_id"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка при получении параметров точки {point_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка сервера: {str(e)}"
        )