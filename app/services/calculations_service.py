import numpy as np
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
import logging

# Настройка логгера для модуля расчётов
logger = logging.getLogger(__name__)

# Выполнение расчётов параметров газа
class GasCalculations:
    # Расчёт влагосодержания газа по температуре точки росы
    @staticmethod
    def calculate_moisture_content(dew_point_temp: float) -> Optional[float]:
        try:
            T = float(dew_point_temp)
            
            # Валидация входного диапазона
            if not (-50 <= T <= 50):
                logger.warning(f"Температура точки росы {T}°C вне диапазона [-50, 50]")
                # Не прерываем расчет, но логируем предупреждение
            
            # Расчёт по формуле
            term1 = np.exp(1.5435 + 0.07374 * T - 0.000307 * T**2)
            term2 = np.exp(-3.1716 + 0.05355 * T - 0.000201 * T**2)
            
            w = (term1 * 1.033) / 40 + term2
            
            # Округление до 3 знаков после запятой
            return round(w, 3)
            
        except Exception as e:
            logger.error(f"Ошибка расчета влагосодержания для T={dew_point_temp}: {e}")
            return None
    # Расчёт массы воды в газе по влагосодержанию и объёму
    @staticmethod
    def calculate_water_volume(moisture_content: float, gas_volume: float) -> Optional[float]:
        try:
            moisture = float(moisture_content)
            volume = float(gas_volume)
            
            # Базовая валидация
            if moisture < 0:
                logger.warning(f"Влагосодержание не может быть отрицательным: {moisture} мг/м³")
                return None
            
            if volume <= 0:
                logger.warning(f"Объём газа должен быть положительным: {volume} м³")
                return None
            
            if volume > 1_000_000:
                logger.warning(f"Объём газа превышает 1 000 000 м³: {volume} м³")
                # Не прерываем, но логируем
            
            # Расчёт
            water_mass_kg = (moisture * volume) / 1_000
            
            # Округление до 3 знаков после запятой
            return round(water_mass_kg, 3)
            
        except Exception as e:
            logger.error(f"Ошибка расчета массы воды: moisture={moisture_content}, volume={gas_volume}: {e}")
            return None
    # Комплексный расчёт: сначала влагосодержание, затем масса воды
    @staticmethod
    def calculate_water_in_gas(dew_point: float, gas_volume: float) -> Optional[Dict[str, float]]:
        try:
            # Шаг 1: Расчёт влагосодержания
            moisture_content = GasCalculations.calculate_moisture_content(dew_point)
            if moisture_content is None:
                logger.error(f"Не удалось рассчитать влагосодержание для ТТР={dew_point}")
                return None
            
            # Шаг 2: Расчёт массы воды
            water_volume = GasCalculations.calculate_water_volume(moisture_content, gas_volume)
            if water_volume is None:
                logger.error(f"Не удалось рассчитать массу воды для влагосодержания={moisture_content}, объём={gas_volume}")
                return None
            
            # Возвращаем оба результата
            return {
                'moisture_content': moisture_content,
                'water_volume': water_volume
            }
            
        except Exception as e:
            logger.error(f"Ошибка полного расчёта water_in_gas: dew_point={dew_point}, gas_volume={gas_volume}: {e}")
            return None
    # Расчёт параметров смеси нескольких газовых потоков
    @staticmethod
    def calculate_gas_mixture(streams: List[Dict[str, float]]) -> Optional[Dict[str, Any]]:
        try:
            if not streams:
                logger.error("Пустой список потоков для расчёта смеси")
                return None
            
            if len(streams) < 2:
                logger.warning(f"Для смеси рекомендуется минимум 2 потоков, получено {len(streams)}")
            
            streams_calculated = []
            total_volume = 0.0
            total_water_mass = 0.0
            weighted_moisture_sum = 0.0  # Σ(W_i × V_i)
            
            # Расчёт каждого потока
            for i, stream in enumerate(streams):
                dew_point = stream.get('dew_point')
                volume = stream.get('gas_volume')
                
                if dew_point is None or volume is None:
                    logger.error(f"Поток {i} не содержит обязательных полей: {stream}")
                    return None
                
                # Расчёт влагосодержания потока
                moisture_content = GasCalculations.calculate_moisture_content(dew_point)
                if moisture_content is None:
                    logger.error(f"Не удалось рассчитать влагосодержание для потока {i}: ТТР={dew_point}")
                    return None
                
                # Расчёт массы воды в потоке
                water_mass = GasCalculations.calculate_water_volume(moisture_content, volume)
                if water_mass is None:
                    logger.error(f"Не удалось рассчитать массу воды для потока {i}: влагосодержание={moisture_content}, объём={volume}")
                    return None
                
                # Суммирование общих показателей
                total_volume += volume
                total_water_mass += water_mass
                weighted_moisture_sum += moisture_content * volume
                
                # Сохранение деталей потока
                streams_calculated.append({
                    'dew_point': round(dew_point, 3),
                    'volume': round(volume, 3),
                    'moisture_content': moisture_content,  # Уже округлено в calculate_moisture_content
                    'water_mass': water_mass  # Уже округлено в calculate_water_volume
                })
            
            # Проверка на нулевой объём
            if total_volume <= 0:
                logger.error(f"Общий объём смеси должен быть положительным: {total_volume}")
                return None
            
            # Расчёт средневзвешенного влагосодержания смеси
            mixture_moisture_content = weighted_moisture_sum / total_volume
            
            # Округление результатов
            total_volume = round(total_volume, 3)
            total_water_mass = round(total_water_mass, 3)
            mixture_moisture_content = round(mixture_moisture_content, 3)
            
            logger.info(f"Расчёт смеси завершён: потоков={len(streams)}, "
                       f"общий объём={total_volume} м³/ч, "
                       f"влажность смеси={mixture_moisture_content} мг/м³, "
                       f"масса воды={total_water_mass} кг")
            
            return {
                'total_volume': total_volume,
                'mixture_moisture_content': mixture_moisture_content,
                'total_water_mass': total_water_mass,
                'streams_calculated': streams_calculated
            }
            
        except Exception as e:
            logger.error(f"Ошибка расчёта смеси газов: {e}", exc_info=True)
            return None
    # Определение нормативной температуры точки росы по ОСТ в зависимости от сезона
    @staticmethod
    def _get_ost_dew_point(date: datetime) -> float:
        # Проверяем что date - это datetime объект
        if not isinstance(date, datetime):
            raise TypeError(f"date должен быть datetime, получен {type(date)}")
        
        # Определяем сезон по дате
        # Летний период: 15 апреля - 15 октября включительно
        is_summer = False
        
        if date.month > 4 and date.month < 10:
            # Май-Сентябрь - точно лето
            is_summer = True
        elif date.month == 4:
            # Апрель: с 15 числа - лето
            if date.day >= 15:
                is_summer = True
        elif date.month == 10:
            # Октябрь: до 15 числа включительно - лето
            if date.day <= 15:
                is_summer = True
        
        # Возвращаем нормативную ТТР
        return -14.0 if is_summer else -20.0
    # Сравнение фактических параметров газа с нормативными по ОСТ
    @staticmethod
    def calculate_ost_comparison(
        actual_dew_point: float,
        gas_volume: Optional[float],
        date: datetime
    ) -> Optional[Dict[str, Any]]:
        try:
            # Валидация входных данных
            if actual_dew_point is None:
                logger.error("Не указана фактическая ТТР")
                return None
            
            if date is None:
                logger.error("Не указана дата для определения сезона")
                return None
            
            # Определение нормативной ТТР по ОСТ
            ost_dew_point = GasCalculations._get_ost_dew_point(date)
            season = "summer" if ost_dew_point == -14.0 else "winter"
            
            logger.debug(f"Дата {date}: сезон={season}, ТТР_норм={ost_dew_point}°C")
            
            # Рассчет фактического влагосодержания
            moisture_content = GasCalculations.calculate_moisture_content(actual_dew_point)
            if moisture_content is None:
                logger.error(f"Не удалось рассчитать влагосодержание для ТТР={actual_dew_point}")
                return None
            
            # Рассчет нормативного влагосодержания
            moisture_content_ost = GasCalculations.calculate_moisture_content(ost_dew_point)
            if moisture_content_ost is None:
                logger.error(f"Не удалось рассчитать нормативное влагосодержание для ТТР={ost_dew_point}")
                return None
            
            # Рассчет разницы
            moisture_difference = moisture_content - moisture_content_ost
            
            # Рассчет массы воды (только если указан объем газа)
            water_mass = None
            if gas_volume is not None:
                water_mass = GasCalculations.calculate_water_volume(moisture_content, gas_volume)
                # Если расчет массы воды неудачен, оставляем None
                if water_mass is None:
                    logger.warning(f"Не удалось рассчитать массу воды для влагосодержания={moisture_content}, объем={gas_volume}")
            
            # Формирование результата
            result = {
                'dew_point': round(float(actual_dew_point), 3),
                'dew_point_ost': round(float(ost_dew_point), 3),
                'moisture_content': round(float(moisture_content), 3),
                'moisture_content_ost': round(float(moisture_content_ost), 3),
                'moisture_difference': round(float(moisture_difference), 3),
                'water_mass': round(float(water_mass), 3) if water_mass is not None else None,
                'season': season
            }
            
            logger.debug(f"Расчет по ОСТ завершен: "
                        f"факт={result['moisture_content']} мг/м³, "
                        f"норма={result['moisture_content_ost']} мг/м³, "
                        f"разница={result['moisture_difference']} мг/м³")
            
            return result
            
        except Exception as e:
            logger.error(f"Ошибка расчета по ОСТ: dew_point={actual_dew_point}, "
                        f"gas_volume={gas_volume}, date={date}: {e}", exc_info=True)
            return None

# Глобальный экземпляр для удобного импорта
gas_calculations = GasCalculations()