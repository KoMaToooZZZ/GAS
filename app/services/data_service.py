from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta, timezone
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.graphql_client import graphql_client
from app.services.database_service import database_service
from app.services.calculations_service import gas_calculations
import logging

# Настройка логгера для модуля получения данных
logger = logging.getLogger(__name__)

# Получение и обработка данных с расчётом влагосодержания
class DataService:
    def __init__(self):
        self.calculator = gas_calculations  # Используем вынесенный сервис расчётов
    # Форматирование datetime для GraphQL запроса в Moscow Time (+03:00)
    @staticmethod
    def _format_datetime(dt: datetime) -> str:
        # Приведение к UTC для единообразия
        if dt.tzinfo is None:
            # Если без таймзоны, предполагаем что это уже локальное Moscow Time
            # Не меняем время, просто добавляем таймзону
            dt_local = dt.replace(tzinfo=timezone(timedelta(hours=3)))
        else:
            # Если с таймзоной, конвертируем в Moscow Time
            # astimezone сохраняет абсолютное время
            moscow_tz = timezone(timedelta(hours=3))
            dt_local = dt.astimezone(moscow_tz)
        
        # Округление до целого часа
        rounded_hour = dt_local.replace(minute=0, second=0, microsecond=0)
        
        # Форматирование как ожидает GraphQL API
        return rounded_hour.strftime("%Y-%m-%d %H:%M:%S.000+0300")
    # Базовый запрос сырых данных через GraphQL API
    async def _get_raw_data(
        self,
        parameter_ids: List[int],
        from_time: datetime,
        to_time: Optional[datetime] = None,
        aggregation_step: str = "STEP_1H",
        page_size: int = 5000
    ) -> List[Dict[str, Any]]:
        from_time_rounded = from_time.replace(minute=0, second=0, microsecond=0)
        from_str = self._format_datetime(from_time_rounded)
        if to_time:
            to_time_rounded = to_time.replace(minute=0, second=0, microsecond=0)
            to_str = self._format_datetime(to_time_rounded)
            moment_interval = f"""
                momentRange: {{
                    fromMoment: "{from_str}",
                    toMoment: "{to_str}"
                }}
            """
        else:
            moment_interval = f'moment: "{from_str}"'
        # Формирование GraphQL запроса
        query = f"""
        query {{
          AggregatParam(
            idParameter: {parameter_ids}
            momentBeginInterval: {{
              {moment_interval}
            }}
            filters: {{}}
            paginated: {{ size: {page_size} }}
            order: {{}}
            aggregationStep: {aggregation_step}
          ) {{
            items {{
              momentBeginInterval
              idParameter
              valueAct
            }}
            pageInfo {{
              count
            }}
          }}
        }}
        """
        # Логирование параметров запроса
        logger.info(f"GraphQL запрос: параметры {parameter_ids}, период {from_str}" + 
                   (f" - {to_str}" if to_time else ""))
        # Выполнение запроса
        result = await graphql_client.execute_query(query)
        aggregat_param = result.get("AggregatParam", {})
        items = aggregat_param.get("items", [])
        # Логирование количества полученных записей
        logger.info(f"Получено {len(items)} записей")
        return items
    # Постраничная загрузка данных за длительный период
    async def _get_paginated_data(
        self,
        parameter_ids: List[int],
        start_time: datetime,
        end_time: datetime,
        aggregation_step: str = "STEP_1H",
        chunk_days: int = 7
    ) -> List[Dict[str, Any]]:
        all_data = []
        current_start = start_time
        # Разбиение периода на части по chunk_days дней
        while current_start < end_time:
            chunk_end = current_start + timedelta(days=chunk_days)
            chunk_end = min(chunk_end, end_time)
            if chunk_end <= current_start:
                break
            # Загрузка данных за часть периода
            chunk_data = await self._get_raw_data(
                parameter_ids=parameter_ids,
                from_time=current_start,
                to_time=chunk_end,
                aggregation_step=aggregation_step,
                page_size=5000
            )
            if chunk_data:
                all_data.extend(chunk_data)
            current_start = chunk_end
        # Логирование завершения пагинации
        logger.info(f"Пагинация завершена: всего {len(all_data)} записей")
        return all_data
    # Получение данных из GraphQL только за отсутствующие часы
    async def _fetch_data_for_missing_hours(
        self,
        dew_point_id: int,
        gas_volume_id: int,
        missing_hours: List[str],
        aggregation_step: str
    ) -> Tuple[List[Dict], List[Dict]]:
        if not missing_hours:
            return [], []
        # Преобразование строк часов в объекты datetime Moscow Time
        missing_times = []
        for hour in missing_hours:
            dt_naive = datetime.strptime(hour, '%Y-%m-%d %H:00:00')
            dt_moscow = dt_naive.replace(tzinfo=timezone(timedelta(hours=3)))
            missing_times.append(dt_moscow)
        # Определение границ запрашиваемого периода
        min_time = min(missing_times)
        max_time = max(missing_times)
        max_time_for_query = max_time
        # Логирование запроса отсутствующих часов
        logger.info(f"Запрос GraphQL за отсутствующие часы: {len(missing_hours)} часов, "
                   f"период {min_time} - {max_time_for_query}")
        # Загрузка всех данных за период
        all_data = await self._get_paginated_data(
            parameter_ids=[dew_point_id, gas_volume_id],
            start_time=min_time,
            end_time=max_time_for_query,
            aggregation_step=aggregation_step
        )
        # Фильтрация: отбираем только данные за запрошенные часы
        dew_data = []
        flow_data = []
        for item in all_data:
            param_id = item.get('idParameter')
            value = item.get('valueAct')
            time = item.get('momentBeginInterval')
            if time:
                time_str = time.strftime('%Y-%m-%d %H:00:00')
                if time_str in missing_hours:
                    if param_id == dew_point_id and value is not None:
                        dew_data.append({
                            'time': time,
                            'dew_point': value
                        })
                    elif param_id == gas_volume_id and value is not None:
                        flow_data.append({
                            'time': time,
                            'gas_flow': value
                        })
        # Логирование количества полученных записей
        logger.info(f"Получено {len(dew_data)} записей ТТР и {len(flow_data)} записей расхода")
        return dew_data, flow_data
    # Основной метод: получение данных с расчётом влагосодержания и нормативов по ОСТ
    async def get_combined_data_with_calculations(
        self,
        point_id: int,
        from_time: datetime,
        to_time: datetime,
        aggregation_step: str,
        dew_point_id: int,
        gas_volume_id: int,
        session: AsyncSession
    ) -> pd.DataFrame:
        # ВАЖНО: from_time и to_time уже должны быть в Moscow Time
        if from_time.tzinfo is None:
            from_time = from_time.replace(tzinfo=timezone(timedelta(hours=3)))
        if to_time.tzinfo is None:
            to_time = to_time.replace(tzinfo=timezone(timedelta(hours=3)))
        # Приведение к Moscow Time и округление до часа
        from_time_moscow = from_time.astimezone(timezone(timedelta(hours=3)))
        to_time_moscow = to_time.astimezone(timezone(timedelta(hours=3)))
        from_time_rounded = from_time_moscow.replace(minute=0, second=0, microsecond=0)
        to_time_rounded = to_time_moscow.replace(minute=0, second=0, microsecond=0)
        start_str = from_time_rounded.replace(tzinfo=None).isoformat()
        end_str = to_time_rounded.replace(tzinfo=None).isoformat()
        # Логирование начала загрузки данных
        logger.info(f"Загрузка данных для точки {point_id}: {start_str} по {end_str}")
        logger.info(f"ID параметров: ТТР={dew_point_id}, Расход={gas_volume_id}")
        # Проверка кэша в БД
        logger.info(f"Проверка кэша в БД для точки {point_id}...")
        try:
            existing_hours = await database_service.check_existing_data(session, point_id, start_str, end_str)
            existing_calculations = await database_service.get_calculations(session, point_id, start_str, end_str)
        except AttributeError:
            logger.warning("Метод get_calculations не найден, используем check_existing_data")
            existing_hours = await database_service.check_existing_data(session, point_id, start_str, end_str)
            existing_calculations = []
        # Определение отсутствующих часов
        if existing_calculations:
            # Логирование количества найденных записей в кэше
            logger.info(f"Найдено {len(existing_calculations)} записей в кэше")
            try:
                missing_hours = await database_service.get_missing_hours(session, point_id, start_str, end_str)
            except AttributeError:
                # Вычисление отсутствующих часов вручную
                missing_hours = []
                current = from_time_rounded.replace(tzinfo=None)
                to_time_naive = to_time_rounded.replace(tzinfo=None)
                while current <= to_time_naive:
                    hour_str = current.strftime('%Y-%m-%d %H:00:00')
                    if hour_str not in existing_hours:
                        missing_hours.append(hour_str)
                    current += timedelta(hours=1)
        else:
            # Логирование отсутствия данных в кэше
            logger.info(f"В кэше нет данных, весь период отсутствует")
            # Формирование полного списка часов
            missing_hours = []
            current = from_time_rounded.replace(tzinfo=None)
            to_time_naive = to_time_rounded.replace(tzinfo=None)
            while current <= to_time_naive:
                missing_hours.append(current.strftime('%Y-%m-%d %H:00:00'))
                current += timedelta(hours=1)
            # Логирование общего количества часов
            logger.info(f"Всего {len(missing_hours)} часов")
        # Загрузка отсутствующих данных и расчёт
        if missing_hours:
            # Логирование запроса отсутствующих часов
            logger.info(f"Запрос GraphQL за {len(missing_hours)} отсутствующих часов")
            dew_data, flow_data = await self._fetch_data_for_missing_hours(
                dew_point_id=dew_point_id,
                gas_volume_id=gas_volume_id,
                missing_hours=missing_hours,
                aggregation_step=aggregation_step
            )
            # Логирование отсутствия данных по ТТР
            if not dew_data:
                logger.warning(f"Нет данных по температуре точки росы (ID={dew_point_id})")
                return pd.DataFrame()
            # Расчёт для каждого часа и сохранение в БД
            calculations_to_save = []
            for dew_item in dew_data:
                # Расчет по ОСТ: используем новый метод с нормативными значениями
                ost_result = self.calculator.calculate_ost_comparison(
                    actual_dew_point=dew_item['dew_point'],
                    gas_volume=None,  # Пока без расхода для расчета
                    date=dew_item['time']
                )
                if ost_result is None:
                    # Логирование ошибки расчёта нормативов
                    logger.warning(f"Не удалось рассчитать нормативные значения для ТТР={dew_item['dew_point']}, время={dew_item['time']}")
                    continue
                # Нахождение расхода газа для этого времени
                gas_flow = None
                for flow_item in flow_data:
                    if flow_item['time'] == dew_item['time']:
                        gas_flow = flow_item['gas_flow']
                        break
                # Если найден расход - пересчитываем с ним
                if gas_flow is not None:
                    ost_result_with_flow = self.calculator.calculate_ost_comparison(
                        actual_dew_point=dew_item['dew_point'],
                        gas_volume=gas_flow,
                        date=dew_item['time']
                    )
                    if ost_result_with_flow is not None:
                        ost_result = ost_result_with_flow
                # Формирование данных для сохранения
                calculation_data = {
                    'time': dew_item['time'],
                    'point_id': point_id,
                    'dew_point': float(dew_item['dew_point']) if dew_item['dew_point'] is not None else None,
                    'gas_flow': float(gas_flow) if gas_flow is not None else None,
                    'moisture_content': ost_result['moisture_content'],
                    # Сохраняем также нормативные значения в расширенные поля (если нужно)
                    'moisture_content_ost': ost_result.get('moisture_content_ost'),
                    'moisture_difference': ost_result.get('moisture_difference')
                }
                calculations_to_save.append(calculation_data)
            # Сохранение расчётов в БД с удалением дубликатов
            if calculations_to_save:
                unique_calculations = []
                seen_times = set()
                for calc in calculations_to_save:
                    time_str = calc['time'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(calc['time'], 'strftime') else str(calc['time'])
                    key = f"{time_str}_{calc['point_id']}"
                    if key not in seen_times:
                        seen_times.add(key)
                        unique_calculations.append(calc)
                    else:
                        # Логирование пропуска дубликата
                        logger.warning(f"Пропускаем дубликат: {calc['time']}")
                if unique_calculations:
                    # Логирование попытки сохранения
                    logger.info(f"Попытка сохранить {len(unique_calculations)} расчётов в БД")
                    try:
                        await database_service.save_bulk_calculations(session, unique_calculations)
                        # Логирование успешного сохранения
                        logger.info(f"Сохранено {len(unique_calculations)} расчётов в БД")
                    except Exception as e:
                        # Логирование ошибки сохранения
                        logger.error(f"Ошибка при сохранении: {e}")
                else:
                    # Логирование отсутствия уникальных расчётов
                    logger.warning("Нет уникальных расчётов для сохранения")
            # Объединение существующих и новых расчетов
            all_calculations = []
            # Добавление существующих расчетов
            for existing_calc in existing_calculations:
                # Для существующих расчетов пересчитываем нормативные значения
                if existing_calc.get('dew_point') is not None and existing_calc.get('time'):
                    try:
                        # Преобразование времени из строки в datetime если нужно
                        calc_time = existing_calc['time']
                        if isinstance(calc_time, str):
                            calc_time = datetime.fromisoformat(calc_time.replace('Z', '+00:00') if 'Z' in calc_time else calc_time)
                        # Пересчет нормативных значений
                        ost_result = self.calculator.calculate_ost_comparison(
                            actual_dew_point=existing_calc['dew_point'],
                            gas_volume=existing_calc.get('gas_flow'),
                            date=calc_time
                        )
                        if ost_result:
                            all_calculations.append({
                                'time': existing_calc['time'],
                                'dew_point': existing_calc.get('dew_point'),
                                'gas_flow': existing_calc.get('gas_flow'),
                                'moisture_content': existing_calc.get('moisture_content'),
                                'moisture_content_ost': ost_result['moisture_content_ost'],
                                'moisture_difference': ost_result['moisture_difference'],
                                'water_mass': ost_result['water_mass'],
                                'dew_point_ost': ost_result['dew_point_ost'],
                                'season': ost_result['season']
                            })
                        else:
                            # Если не удалось рассчитать ОСТ, возвращаем только фактические значения
                            all_calculations.append(existing_calc)
                    except Exception as e:
                        # Логирование ошибки пересчета ОСТ
                        logger.warning(f"Ошибка пересчета ОСТ для существующих данных: {e}")
                        all_calculations.append(existing_calc)
                else:
                    all_calculations.append(existing_calc)
            # Добавление новых расчетов с нормативными значениями
            for calc in calculations_to_save:
                # Пересчитываем с нормативными значениями (на случай если gas_flow изменился)
                ost_result = self.calculator.calculate_ost_comparison(
                    actual_dew_point=calc['dew_point'],
                    gas_volume=calc.get('gas_flow'),
                    date=calc['time']
                )
                if ost_result:
                    all_calculations.append({
                        'time': calc['time'],
                        'dew_point': calc['dew_point'],
                        'gas_flow': calc['gas_flow'],
                        'moisture_content': calc['moisture_content'],
                        'moisture_content_ost': ost_result['moisture_content_ost'],
                        'moisture_difference': ost_result['moisture_difference'],
                        'water_mass': ost_result['water_mass'],
                        'dew_point_ost': ost_result['dew_point_ost'],
                        'season': ost_result['season']
                    })
                else:
                    all_calculations.append(calc)
        else:
            # Логирование использования кэша
            logger.info("Нет отсутствующих часов - используем данные из кэша")
            all_calculations = []
            # Для существующих расчетов добавляем нормативные значения
            for existing_calc in existing_calculations:
                if existing_calc.get('dew_point') is not None and existing_calc.get('time'):
                    try:
                        # Преобразование времени из строки в datetime если нужно
                        calc_time = existing_calc['time']
                        if isinstance(calc_time, str):
                            calc_time = datetime.fromisoformat(calc_time.replace('Z', '+00:00') if 'Z' in calc_time else calc_time)
                        # Рассчет нормативных значений
                        ost_result = self.calculator.calculate_ost_comparison(
                            actual_dew_point=existing_calc['dew_point'],
                            gas_volume=existing_calc.get('gas_flow'),
                            date=calc_time
                        )
                        if ost_result:
                            all_calculations.append({
                                'time': existing_calc['time'],
                                'dew_point': existing_calc.get('dew_point'),
                                'gas_flow': existing_calc.get('gas_flow'),
                                'moisture_content': existing_calc.get('moisture_content'),
                                'moisture_content_ost': ost_result['moisture_content_ost'],
                                'moisture_difference': ost_result['moisture_difference'],
                                'water_mass': ost_result['water_mass'],
                                'dew_point_ost': ost_result['dew_point_ost'],
                                'season': ost_result['season']
                            })
                        else:
                            all_calculations.append(existing_calc)
                    except Exception as e:
                        # Логирование ошибки расчета ОСТ
                        logger.warning(f"Ошибка расчета ОСТ для кэшированных данных: {e}")
                        all_calculations.append(existing_calc)
                else:
                    all_calculations.append(existing_calc)
        # Проверка наличия данных
        if not all_calculations:
            # Логирование отсутствия данных
            logger.warning(f"Нет данных для точки {point_id} за указанный период")
            return pd.DataFrame()
        # Формирование DataFrame с результатами
        df = pd.DataFrame(all_calculations)
        # Приведение колонки времени к единому формату
        if 'time' in df.columns:
            df = df.rename(columns={'time': 'momentBeginInterval'})
        if not df.empty and 'momentBeginInterval' in df.columns:
            try:
                # Преобразование в Moscow Time
                if isinstance(df['momentBeginInterval'].iloc[0], str):
                    # Если строка, парсим с учетом таймзоны
                    df['momentBeginInterval'] = pd.to_datetime(df['momentBeginInterval'])
                
                # Проверка, что все в Moscow Time
                for idx, dt in enumerate(df['momentBeginInterval']):
                    if isinstance(dt, pd.Timestamp):
                        if dt.tz is None:
                            # Без таймзоны - добавляем Moscow Time
                            df.at[idx, 'momentBeginInterval'] = dt.tz_localize('Europe/Moscow')
                        elif str(dt.tz) != 'Europe/Moscow':
                            # Другая таймзона - конвертируем в Moscow Time
                            df.at[idx, 'momentBeginInterval'] = dt.tz_convert('Europe/Moscow')
                df = df.sort_values('momentBeginInterval')
            except Exception as e:
                # Логирование ошибки обработки времени
                logger.error(f"Ошибка при обработке времени: {e}")
                try:
                    df['momentBeginInterval'] = pd.to_datetime(df['momentBeginInterval'])
                    df = df.sort_values('momentBeginInterval')
                except Exception as e2:
                    logger.error(f"Ошибка при сортировке: {e2}")
        # КОНТРОЛЬНАЯ ПРОВЕРКА: убедимся, что нет дубликатов времени
        if not df.empty and 'momentBeginInterval' in df.columns:
            duplicate_count = df['momentBeginInterval'].duplicated().sum()
            if duplicate_count > 0:
                logger.warning(f"Найдено {duplicate_count} дубликатов времени. Удаляем...")
                df = df.drop_duplicates(subset=['momentBeginInterval'], keep='first')
        # Вывод отладочной информации
        if not df.empty:
            logger.info(f" Подготовлено {len(df)} точек для графика")
            logger.info(f"Первая точка: {df['momentBeginInterval'].iloc[0]}")
            logger.info(f"Последняя точка: {df['momentBeginInterval'].iloc[-1]}")
            # Проверка наличия новых полей
            new_fields = ['moisture_content_ost', 'moisture_difference', 'water_mass', 'dew_point_ost', 'season']
            for field in new_fields:
                if field in df.columns:
                    non_null_count = df[field].notna().sum()
                    logger.info(f"Поле '{field}': заполнено в {non_null_count} из {len(df)} записей")
        return df
    # Подготовка DataFrame из данных кэша
    def _prepare_dataframe_from_cache(self, calculations: List[Dict[str, Any]]) -> pd.DataFrame:
        if not calculations:
            return pd.DataFrame()
        df = pd.DataFrame(calculations)
        # Приведение колонки времени
        if 'time' in df.columns:
            df = df.rename(columns={'time': 'momentBeginInterval'})
        # Сортировка по времени
        if not df.empty and 'momentBeginInterval' in df.columns:
            try:
                df['momentBeginInterval'] = pd.to_datetime(df['momentBeginInterval'])
                df = df.sort_values('momentBeginInterval')
            except Exception as e:
                logger.error(f"Ошибка при обработке времени из кэша: {e}")
        # Логирование использования кэша
        logger.info(f"Использованы данные из кэша: {len(df)} записей")
        return df
    # Проверка подключения к GraphQL API
    async def test_connection(self) -> bool:
        try:
            query = """
            query {
              __schema {
                types {
                  name
                }
              }
            }
            """
            await graphql_client.execute_query(query)
            # Логирование успешного подключения
            logger.info("Подключение к GraphQL API успешно")
            return True
        except Exception as e:
            # Логирование ошибки подключения
            logger.error(f"Ошибка подключения к GraphQL API: {e}")
            return False
# Создание глобального экземпляра сервиса
data_service = DataService()