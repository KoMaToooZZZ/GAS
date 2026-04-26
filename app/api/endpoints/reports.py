import logging
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import FileResponse
from typing import Optional
import os

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.report_schemas import ExportRequest, ExportResponse, ReportInfo
from app.services.report_service import report_service

logger = logging.getLogger(__name__)

# Создаём роутер без префикса - эндпоинты будут доступны по прямым путям /reports/*
router = APIRouter()


# Эндпоинт: генерация и экспорт отчета с данными о точках замера
@router.post("/reports/export", response_model=ExportResponse)
async def export_report(
    request: ExportRequest,                          # Данные для формирования отчета
    background_tasks: BackgroundTasks,               # Менеджер фоновых задач FastAPI
    db: AsyncSession = Depends(get_db)               # Асинхронная сессия БД, внедряется через Depends
) -> ExportResponse:
    try:
        # Валидация: проверка поддерживаемого формата файла
        if request.format not in ['xlsx', 'pdf', 'doc']:
            raise HTTPException(
                status_code=400,
                detail=f"Неподдерживаемый формат: {request.format}. Доступно: xlsx, pdf, doc"
            )
        
        # Валидация: проверка корректности временного периода
        if request.start_date >= request.end_date:
            raise HTTPException(
                status_code=400,
                detail="Дата начала должна быть раньше даты окончания"
            )
        
        # Валидация: проверка наличия хотя бы одной точки замера
        if not request.point_ids:
            raise HTTPException(
                status_code=400,
                detail="Не выбраны точки замера"
            )
        
        # Генерация отчета через сервисный слой, который инкапсулирует бизнес-логику
        report_info = await report_service.generate_report(
            db=db,
            format=request.format,
            start_date=request.start_date,
            end_date=request.end_date,
            point_ids=request.point_ids,
            title=request.title
        )
        
        logger.info(f"Сгенерирован отчет {report_info['report_id']} в формате {request.format}")
        
        # Формируем URL для скачивания сгенерированного файла
        download_url = f"/api/reports/download/{report_info['filename']}"
        
        # Добавляем фоновую задачу на очистку старых отчетов
        background_tasks.add_task(cleanup_old_reports)
        
        # Формируем ответ с метаданными сгенерированного отчета
        return ExportResponse(
            success=True,
            report_id=report_info['report_id'],
            download_url=download_url,
            file_size=report_info['file_size'],
            message=f"Отчет успешно сгенерирован. Точки: {report_info['point_count']}, Записей: {report_info['data_points']}",
            filename=report_info['filename']
        )
        
    except ValueError as e:
        # Ошибки валидации данных
        logger.error(f"Ошибка валидации при генерации отчета: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Любые другие ошибки при генерации отчета
        logger.error(f"Ошибка генерации отчета: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка генерации отчета: {str(e)}")


# Эндпоинт: скачивание ранее сгенерированного отчета по имени файла
@router.get("/reports/download/{filename}")
async def download_report(
    filename: str  # Имя файла отчета, переданное в пути URL
) -> FileResponse:
    # Безопасность: предотвращаем path traversal атаки через нормализацию пути
    safe_filename = os.path.basename(filename)
    
    # Безопасность: проверяем, что это действительно файл отчета
    if not safe_filename.startswith('report_'):
        raise HTTPException(status_code=400, detail="Некорректное имя файла")
    
    # Безопасность: разрешаем только файлы с допустимыми расширениями
    if not safe_filename.endswith(('.xlsx', '.pdf', '.doc', '.docx')):
        raise HTTPException(status_code=400, detail="Некорректный формат файла")
    
    # Формируем полный путь к файлу в директории отчетов
    filepath = os.path.join(report_service.reports_dir, safe_filename)
    
    # Проверяем физическое существование файла перед отправкой
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Файл не найден")
    
    # Определяем MIME-тип для корректной обработки файла браузером
    content_type = {
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        '.pdf': 'application/pdf',
        '.doc': 'application/msword',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    }.get(os.path.splitext(safe_filename)[1], 'application/octet-stream')
    
    # Возвращаем файл как ответ с правильными заголовками
    return FileResponse(
        path=filepath,
        filename=safe_filename,
        media_type=content_type
    )


# Эндпоинт: получение списка всех доступных отчетов в системе
@router.get("/reports/list")
async def list_reports() -> list[ReportInfo]:
    try:
        reports_dir = report_service.reports_dir
        
        # Если директория отчетов не существует, возвращаем пустой список
        if not os.path.exists(reports_dir):
            return []
        
        reports = []
        
        # Сканируем директорию и фильтруем только файлы отчетов
        for filename in os.listdir(reports_dir):
            if filename.startswith('report_') and any(filename.endswith(ext) for ext in ['.xlsx', '.pdf', '.doc', '.docx']):
                filepath = os.path.join(reports_dir, filename)
                stats = os.stat(filepath)
                
                # Извлекаем идентификатор отчета из имени файла
                report_id = filename.split('_')[1].split('.')[0]
                report_format = filename.split('.')[-1]
                
                # Формируем объект с информацией об отчете
                reports.append(ReportInfo(
                    id=report_id,
                    format=report_format,
                    created_at=stats.st_ctime,
                    point_count=0,  # TODO: извлечь из метаданных
                    period_start=None,  # TODO: извлечь из метаданных
                    period_end=None,    # TODO: извлечь из метаданных
                    file_size=stats.st_size,
                    download_url=f"/api/reports/download/{filename}"
                ))
        
        logger.info(f"Получен список из {len(reports)} отчетов")
        return reports
        
    except Exception as e:
        logger.error(f"Ошибка получения списка отчетов: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка получения списка отчетов: {str(e)}")


# Эндпоинт: удаление отчета по его идентификатору
@router.delete("/reports/{report_id}")
async def delete_report(
    report_id: str  # Уникальный идентификатор отчета, переданный в пути URL
) -> dict:
    try:
        reports_dir = report_service.reports_dir
        
        # Ищем файл отчета, содержащий указанный ID в имени
        for filename in os.listdir(reports_dir):
            if report_id in filename:
                filepath = os.path.join(reports_dir, filename)
                
                if os.path.exists(filepath):
                    os.remove(filepath)
                    logger.info(f"Удален отчет {report_id}")
                    return {"success": True, "message": f"Отчет {report_id} удален"}
        
        # Если файл не найден, возвращаем 404
        raise HTTPException(status_code=404, detail=f"Отчет {report_id} не найден")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка удаления отчета {report_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка удаления отчета: {str(e)}")


# Вспомогательная функция: фоновая очистка устаревших отчетов
def cleanup_old_reports(
    max_age_hours: int = 24  # Максимальный возраст файла в часах
) -> None:
    try:
        reports_dir = report_service.reports_dir
        
        # Если директория не существует, очищать нечего
        if not os.path.exists(reports_dir):
            return
        
        import time
        current_time = time.time()
        
        # Сканируем все файлы в директории отчетов
        for filename in os.listdir(reports_dir):
            filepath = os.path.join(reports_dir, filename)
            
            # Проверяем, что это файл
            if os.path.isfile(filepath):
                # Вычисляем возраст файла в часах
                file_age_hours = (current_time - os.path.getmtime(filepath)) / 3600
                
                # Если файл старше допустимого возраста, удаляем его
                if file_age_hours > max_age_hours:
                    os.remove(filepath)
                    logger.info(f"Удален старый отчет: {filename}")
                    
    except Exception as e:
        logger.error(f"Ошибка очистки старых отчетов: {e}")