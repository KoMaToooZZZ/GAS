from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Optional, List, Any
import logging

from app.schemas.calculator_schemas import (
    # Простой калькулятор
    CalculatorRequest, 
    CalculatorResponse,
    CalculatorResults,
    CalculatorErrorResponse,
    
    # Калькулятор смеси
    MixtureRequest,
    MixtureResponse,
    StreamCalculation,
    GasStream
)
from app.services.calculations_service import gas_calculations

# Создаём логгер
logger = logging.getLogger(__name__)

# Создаём роутер с тегом "calculator" для группировки в документации
router = APIRouter(prefix="/calculator", tags=["calculator"])

# ПРОСТОЙ КАЛЬКУЛЯТОР
@router.post(
    "/moisture",
    response_model=CalculatorResponse,
    responses={
        400: {"model": CalculatorErrorResponse, "description": "Ошибка валидации или расчёта"},
        500: {"model": CalculatorErrorResponse, "description": "Внутренняя ошибка сервера"}
    }
)
async def calculate_moisture(
    request: CalculatorRequest
) -> CalculatorResponse:
    try:
        logger.info(f"Запрос на расчёт: ТТР={request.dew_point}°C, Объём={request.gas_volume} м³/ч")
        
        # Выполняем полный расчёт через сервис
        calculation_result = gas_calculations.calculate_water_in_gas(
            dew_point=request.dew_point,
            gas_volume=request.gas_volume
        )
        
        # Проверяем результат расчёта
        if not calculation_result:
            error_msg = f"Не удалось выполнить расчёт для ТТР={request.dew_point}°C, объём={request.gas_volume} м³/ч"
            logger.error(error_msg)
            raise HTTPException(
                status_code=400,
                detail=error_msg
            )
        
        # Формируем успешный ответ
        response = CalculatorResponse(
            success=True,
            input=request,
            results=CalculatorResults(
                moisture_content=calculation_result['moisture_content'],
                water_volume=calculation_result['water_volume']
            ),
            units={
                "dew_point": "°C",
                "gas_volume": "м³/ч",
                "moisture_content": "мг/м³",
                "water_volume": "кг"
            },
            message=f"Расчёт выполнен успешно. Влагосодержание: {calculation_result['moisture_content']} мг/м³"
        )
        
        logger.info(f"Расчёт успешен: влагосодержание={calculation_result['moisture_content']} мг/м³, "
                   f"масса воды={calculation_result['water_volume']} кг")
        
        return response
        
    except HTTPException:
        # Пробрасываем HTTP исключения дальше (например, 400)
        raise
        
    except Exception as e:
        # Логируем непредвиденную ошибку
        error_msg = f"Внутренняя ошибка при расчёте: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=error_msg
        )

# КАЛЬКУЛЯТОР СМЕСИ ГАЗОВ
@router.post(
    "/mixture",
    response_model=MixtureResponse,
    responses={
        400: {"model": CalculatorErrorResponse, "description": "Ошибка валидации или расчёта"},
        500: {"model": CalculatorErrorResponse, "description": "Внутренняя ошибка сервера"}
    }
)
async def calculate_mixture(
    request: MixtureRequest
) -> MixtureResponse:
    try:
        logger.info(f"Запрос на расчёт смеси: {len(request.streams)} потоков")
        
        # Преобразуем Pydantic объекты в словари для сервиса
        streams_data = [
            {
                'dew_point': stream.dew_point,
                'gas_volume': stream.gas_volume
            }
            for stream in request.streams
        ]
        
        # Выполняем расчёт смеси через сервис
        mixture_result = gas_calculations.calculate_gas_mixture(streams_data)
        
        # Проверяем результат расчёта
        if not mixture_result:
            error_msg = f"Не удалось выполнить расчёт смеси для {len(request.streams)} потоков"
            logger.error(error_msg)
            raise HTTPException(
                status_code=400,
                detail=error_msg
            )
        
        # Преобразуем детали потоков в Pydantic объекты
        streams_calculated = []
        for stream_data in mixture_result['streams_calculated']:
            stream_calc = StreamCalculation(
                dew_point=stream_data['dew_point'],
                volume=stream_data['volume'],
                moisture_content=stream_data['moisture_content'],
                water_mass=stream_data['water_mass']
            )
            streams_calculated.append(stream_calc)
        
        # Формируем успешный ответ
        response = MixtureResponse(
            success=True,
            total_volume=mixture_result['total_volume'],
            mixture_moisture_content=mixture_result['mixture_moisture_content'],
            total_water_mass=mixture_result['total_water_mass'],
            streams_calculated=streams_calculated,
            units={
                "dew_point": "°C",
                "volume": "м³/ч",
                "moisture_content": "мг/м³",
                "water_mass": "кг",
                "total_volume": "м³/ч",
                "mixture_moisture_content": "мг/м³",
                "total_water_mass": "кг"
            },
            message=f"Расчёт смеси выполнен успешно. Среднее влагосодержание: {mixture_result['mixture_moisture_content']} мг/м³"
        )
        
        logger.info(f"Расчёт смеси успешен: "
                   f"потоков={len(request.streams)}, "
                   f"объём={mixture_result['total_volume']} м³/ч, "
                   f"влажность={mixture_result['mixture_moisture_content']} мг/м³, "
                   f"вода={mixture_result['total_water_mass']} кг")
        
        return response
        
    except HTTPException:
        raise
        
    except Exception as e:
        error_msg = f"Внутренняя ошибка при расчёте смеси: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=error_msg
        )

# ИНФОРМАЦИОННЫЕ ЭНДПОИНТЫ
@router.get("/info")
async def calculator_info() -> Dict[str, Any]:
    return {
        "name": "Калькуляторы влагосодержания газа",
        "description": "Расчёт влагосодержания и массы воды в газе",
        "endpoints": {
            "simple_calculator": {
                "method": "POST",
                "path": "/api/calculator/moisture",
                "description": "Расчёт для одного потока газа"
            },
            "mixture_calculator": {
                "method": "POST", 
                "path": "/api/calculator/mixture",
                "description": "Расчёт для смеси нескольких потоков газа"
            },
            "info": {
                "method": "GET",
                "path": "/api/calculator/info",
                "description": "Эта информация"
            }
        },
        "formulas": {
            "moisture_content": "term1 = exp(1.5435 + 0.07374*T - 0.000307*T²); "
                               "term2 = exp(-3.1716 + 0.05355*T - 0.000201*T²); "
                               "w = (term1 * 1.033) / 40 + term2",
            "water_volume": "масса_воды_кг = (влаго_мг_м³ × объём_м³) / 1 000 000",
            "mixture_moisture": "W_смеси = Σ(W_i × V_i) / ΣV_i",
            "total_water_mass": "M_общ = Σ(W_i × V_i) / 1 000 000"
        },
        "limits": {
            "dew_point": "от -50 до +50 °C",
            "gas_volume": "от 0 до 1 000 000 м³/ч",
            "streams_count": "от 2 до 10 потоков (для смеси)"
        },
        "units": {
            "dew_point": "°C",
            "gas_volume": "м³/ч",
            "moisture_content": "мг/м³",
            "water_volume": "кг",
            "water_mass": "кг"
        }
    }

@router.get("/health")
async def calculator_health() -> Dict[str, str]:
    """
    Проверка работоспособности калькуляторов.
    """
    return {
        "status": "healthy",
        "service": "gas_calculations",
        "message": "Калькуляторы влагосодержания работают нормально"
    }