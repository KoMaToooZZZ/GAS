from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import MeasurementPoint, HumidityCalculation
from app.core.database import AsyncSessionLocal, create_tables
import logging

# Настройка логгера для модуля работы с базой данных
logger = logging.getLogger(__name__)
# Сервис для работы с базой данных
class DatabaseService:
    # Подключение к базе данных и создание таблиц
    async def connect(self) -> None:
        try:
            await create_tables()
            # Логирование успешного подключения
            logger.info("Подключение к базе данных через SQLAlchemy установлено")
        except Exception as e:
            # Логирование ошибки подключения
            logger.error(f"Ошибка подключения к базе данных: {e}")
            raise
    # Получение всех точек замера из базы данных
    async def get_all_points(self, session: AsyncSession) -> List[Dict[str, Any]]:
        try:
            stmt = select(MeasurementPoint).order_by(MeasurementPoint.point_id)
            result = await session.execute(stmt)
            points = result.scalars().all()
            points_list = [point.to_dict() for point in points]
            # Логирование количества полученных точек
            logger.info(f"Получено {len(points_list)} точек из базы данных")
            return points_list
        except Exception as e:
            # Логирование ошибки получения списка точек
            logger.error(f"Ошибка при получении списка точек: {e}")
            raise
    # Получение параметров конкретной точки замера
    async def get_point_parameters(self, session: AsyncSession, point_id: int) -> Optional[Dict[str, Any]]:
        try:
            stmt = select(MeasurementPoint).where(MeasurementPoint.point_id == point_id)
            result = await session.execute(stmt)
            point = result.scalar_one_or_none()
            if point:
                point_data = point.to_dict()
                # Логирование найденной точки
                logger.debug(f"Найдена точка {point_id}: {point.point_name}")
                return point_data
            else:
                # Логирование отсутствия точки
                logger.warning(f"Точка с ID {point_id} не найдена")
                return None
        except Exception as e:
            # Логирование ошибки получения параметров точки
            logger.error(f"Ошибка при получении параметров точки {point_id}: {e}")
            raise
    # Проверка существующих данных в базе за период
    async def check_existing_data(self, session: AsyncSession, point_id: int, start_time: str, end_time: str) -> List[str]:
        try:
            # Преобразование строк в объекты datetime Moscow Time
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00') if 'Z' in start_time else start_time)
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00') if 'Z' in end_time else end_time)
            # Добавление таймзоны Moscow Time
            start_dt_moscow = start_dt.replace(tzinfo=timezone(timedelta(hours=3)))
            end_dt_moscow = end_dt.replace(tzinfo=timezone(timedelta(hours=3)))
            # Запрос: time >= start AND time <= end
            stmt = select(
                func.to_char(HumidityCalculation.time, 'YYYY-MM-DD HH24:00:00').label('hour_str')
            ).where(
                and_(
                    HumidityCalculation.point_id == point_id,
                    HumidityCalculation.time >= start_dt_moscow,
                    HumidityCalculation.time <= end_dt_moscow
                )
            ).distinct().order_by('hour_str')
            result = await session.execute(stmt)
            hours = [row.hour_str for row in result.all()]
            # Логирование количества существующих часов
            logger.debug(f"Для точки {point_id} найдено {len(hours)} существующих часов")
            return hours
        except Exception as e:
            # Логирование ошибки проверки данных
            logger.error(f"Ошибка при проверке существующих данных: {e}")
            return []
    # Вычисление отсутствующих часов в базе данных
    async def get_missing_hours(self, session: AsyncSession, point_id: int, start_time: str, end_time: str) -> List[str]:
        try:
            # Преобразование строк времени в Moscow Time
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00') if 'Z' in start_time else start_time)
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00') if 'Z' in end_time else end_time)
            start_dt_moscow = start_dt.replace(tzinfo=timezone(timedelta(hours=3)))
            end_dt_moscow = end_dt.replace(tzinfo=timezone(timedelta(hours=3)))
            # Создание списка всех часов в периоде (Moscow Time)
            all_hours = []
            current = start_dt_moscow.replace(minute=0, second=0, microsecond=0)
            end_inclusive = end_dt_moscow.replace(minute=0, second=0, microsecond=0)
            while current <= end_inclusive:
                all_hours.append(current.strftime('%Y-%m-%d %H:00:00'))
                current += timedelta(hours=1)
            # Логирование общего количества часов в периоде
            logger.debug(f"Период: всего {len(all_hours)} часов")
            # Получение существующих часов
            existing_hours = await self.check_existing_data(session, point_id, start_time, end_time)
            # Нахождение разницы
            existing_set = set(existing_hours)
            missing_hours = [hour for hour in all_hours if hour not in existing_set]
            missing_hours.sort()
            # Логирование количества отсутствующих часов
            logger.info(f"Для точки {point_id}: всего {len(all_hours)} часов, отсутствует {len(missing_hours)}")
            return missing_hours
        except Exception as e:
            # Логирование ошибки вычисления отсутствующих часов
            logger.error(f"Ошибка при вычислении отсутствующих часов: {e}")
            return []
    # Проверка заполненности периода в базе данных
    async def is_period_complete(self, session: AsyncSession, point_id: int, start_time: str, end_time: str) -> bool:
        missing_hours = await self.get_missing_hours(session, point_id, start_time, end_time)
        return len(missing_hours) == 0
    # Сохранение одного расчёта в базу данных
    async def save_calculation(self, session: AsyncSession, calculation_data: Dict[str, Any]) -> None:
        try:
            calc_time = calculation_data['time']
            # Проверка, что время в Moscow Time (+03:00)
            if calc_time.tzinfo is None:
                calc_time = calc_time.replace(tzinfo=timezone(timedelta(hours=3)))
            elif calc_time.tzinfo != timezone(timedelta(hours=3)):
                # Если другая таймзона, конвертируем в Moscow Time
                moscow_tz = timezone(timedelta(hours=3))
                calc_time = calc_time.astimezone(moscow_tz)
            # Создание объекта расчета с новыми полями
            calculation = HumidityCalculation(
                time=calc_time,  # Moscow Time!
                point_id=calculation_data['point_id'],
                dew_point_value=calculation_data.get('dew_point'),
                gas_flow_value=calculation_data.get('gas_flow'),
                moisture_content=calculation_data['moisture_content'],
                # Новые поля для ОСТ:
                moisture_content_ost=calculation_data.get('moisture_content_ost'),
                moisture_difference=calculation_data.get('moisture_difference'),
                water_mass=calculation_data.get('water_mass'),
                dew_point_ost=calculation_data.get('dew_point_ost'),
                season=calculation_data.get('season')
            )
            session.add(calculation)
            await session.commit()
            # Логирование сохранённого расчёта
            logger.debug(f"Сохранён расчёт для точки {calculation_data['point_id']} на {calc_time}")
        except Exception as e:
            # Логирование ошибки сохранения расчёта
            logger.error(f"Ошибка при сохранении расчёта: {e}")
            await session.rollback()
            raise
    # Получение сохранённых расчётов за период
    async def get_calculations(self, session: AsyncSession, point_id: int, start_time: str, end_time: str) -> List[Dict[str, Any]]:
        try:
            # Преобразование в Moscow Time
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00') if 'Z' in start_time else start_time)
            end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00') if 'Z' in end_time else end_time)
            start_dt_moscow = start_dt.replace(tzinfo=timezone(timedelta(hours=3)))
            end_dt_moscow = end_dt.replace(tzinfo=timezone(timedelta(hours=3)))
            stmt = select(HumidityCalculation).where(
                and_(
                    HumidityCalculation.point_id == point_id,
                    HumidityCalculation.time >= start_dt_moscow,
                    HumidityCalculation.time <= end_dt_moscow
                )
            ).order_by(HumidityCalculation.time)
            result = await session.execute(stmt)
            calculations = result.scalars().all()
            calculations_list = []
            for calc in calculations:
                calc_dict = calc.to_dict()
                calculations_list.append({
                    'time': calc_dict.get('time'),
                    'dew_point': calc_dict.get('dew_point'),
                    'gas_flow': calc_dict.get('gas_flow'),
                    'moisture_content': calc_dict.get('moisture_content'),
                    # НОВЫЕ ПОЛЯ:
                    'moisture_content_ost': calc_dict.get('moisture_content_ost'),
                    'moisture_difference': calc_dict.get('moisture_difference'),
                    'water_mass': calc_dict.get('water_mass'),
                    'dew_point_ost': calc_dict.get('dew_point_ost'),
                    'season': calc_dict.get('season')
                })
            # Логирование количества полученных расчётов
            logger.debug(f"Получено {len(calculations_list)} расчётов для точки {point_id}")
            return calculations_list
        except Exception as e:
            # Логирование ошибки получения расчётов
            logger.error(f"Ошибка при получении расчётов: {e}")
            return []
    # Пакетное сохранение расчётов в базу данных
    async def save_bulk_calculations(self, session: AsyncSession, calculations: List[Dict[str, Any]]) -> None:
        if not calculations:
            # Логирование отсутствия данных для сохранения
            logger.info("Нет данных для сохранения")
            return
        try:
            # Логирование начала сохранения
            logger.info(f"СОХРАНЕНИЕ В БД: {len(calculations)} записей")
            values_to_insert = []
            for calc in calculations:
                calc_time = calc['time']
                # Проверка, что время в Moscow Time
                if calc_time.tzinfo is None:
                    calc_time = calc_time.replace(tzinfo=timezone(timedelta(hours=3)))
                elif calc_time.tzinfo != timezone(timedelta(hours=3)):
                    moscow_tz = timezone(timedelta(hours=3))
                    calc_time = calc_time.astimezone(moscow_tz)
                # Подготавка данных с новыми полями
                values_to_insert.append({
                    'time': calc_time,
                    'point_id': calc['point_id'],
                    'dew_point_value': calc.get('dew_point'),
                    'gas_flow_value': calc.get('gas_flow'),
                    'moisture_content': calc['moisture_content'],
                    # Новые поля:
                    'moisture_content_ost': calc.get('moisture_content_ost'),
                    'moisture_difference': calc.get('moisture_difference'),
                    'water_mass': calc.get('water_mass'),
                    'dew_point_ost': calc.get('dew_point_ost'),
                    'season': calc.get('season')
                })
            if values_to_insert:
                times = [v['time'] for v in values_to_insert]
                point_id = values_to_insert[0]['point_id']
                # Проверка существующих записей
                stmt = select(HumidityCalculation.time).where(
                    and_(
                        HumidityCalculation.point_id == point_id,
                        HumidityCalculation.time.in_(times)
                    )
                )
                result = await session.execute(stmt)
                existing_times = {row.time for row in result.scalars().all()}
                # Фильтрация только новых записей
                new_values = [v for v in values_to_insert if v['time'] not in existing_times]
                if new_values:
                    # Логирование количества новых записей
                    logger.info(f"Найдено {len(new_values)} новых записей для сохранения")
                    for value in new_values:
                        calculation = HumidityCalculation(**value)
                        session.add(calculation)
                    await session.commit()
                    # Логирование успешного сохранения
                    logger.info(f"УСПЕШНО СОХРАНЕНО: {len(new_values)} записей в БД")
                else:
                    # Логирование отсутствия новых записей
                    logger.info("Все записи уже существуют в БД")
        except Exception as e:
            # Логирование ошибки сохранения
            logger.error(f"ОШИБКА СОХРАНЕНИЯ: {e}", exc_info=True)
            await session.rollback()
            raise
    # Проверка подключения к базе данных
    async def test_connection(self) -> bool:
        try:
            async with AsyncSessionLocal() as session:
                return True
        except Exception as e:
            # Логирование ошибки проверки подключения
            logger.error(f"Ошибка проверки подключения к БД: {e}")
            return False
    # Закрытие соединений с базой данных
    async def close(self) -> None:
        # Логирование закрытия соединений
        logger.info("Соединения с базой данных будут закрыты автоматически")

# Создание глобального экземпляра сервиса
database_service = DatabaseService()