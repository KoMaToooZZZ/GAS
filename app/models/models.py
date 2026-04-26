from sqlalchemy import Column, Integer, String, DateTime, Numeric, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

# Создание базового класса для всех моделей
Base = declarative_base()


# Модель для таблицы measurement_points (точки замера)
class MeasurementPoint(Base):
    # Имя таблицы в базе данных
    __tablename__ = 'measurement_points'
    
    # Первичный ключ — уникальный ID точки
    point_id = Column(Integer, primary_key=True, doc="Уникальный идентификатор точки")
    
    # Название точки (обязательное поле)
    point_name = Column(
        String(255), 
        nullable=False, 
        doc="Название точки замера (например, 'ГИС-1, Мышкинское ЛПУ МГ')"
    )
    
    # Название ЛПУ (линейно-производственного управления)
    lpu_name = Column(
        String(255), 
        nullable=True,  # Может быть NULL
        doc="Название линейно-производственного управления"
    )
    
    # Название ГИС (газоизмерительной станции)
    gis_name = Column(
        String(255), 
        nullable=True,  # Может быть NULL
        doc="Название газоизмерительной станции"
    )
    
    # ID параметра температуры точки росы в GraphQL API (обязательное)
    dew_point_id = Column(
        Integer, 
        nullable=False, 
        doc="ID параметра температуры точки росы в промышленной БД"
    )
    
    # ID параметра расхода газа в GraphQL API (обязательное)
    gas_flow_id = Column(
        Integer, 
        nullable=False, 
        doc="ID параметра расхода газа в промышленной БД"
    )
    
    # Дата и время создания записи (автоматически)
    created_at = Column(
        DateTime, 
        default=datetime.utcnow,  # Автоматически при создании
        doc="Дата и время создания записи"
    )
    
    # Метод для удобного представления объекта
    def __repr__(self):
        return f"<MeasurementPoint(point_id={self.point_id}, name='{self.point_name}')>"
    
    # Метод для преобразования в словарь (удобно для API)
    def to_dict(self):
        return {
            'point_id': self.point_id,
            'point_name': self.point_name,
            'lpu_name': self.lpu_name,
            'gis_name': self.gis_name,
            'dew_point_id': self.dew_point_id,
            'gas_flow_id': self.gas_flow_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


# Модель для таблицы humidity_calculations (расчёты влагосодержания)
class HumidityCalculation(Base):
    # Имя таблицы в базе данных
    __tablename__ = 'humidity_calculations'
    
    # Автоинкрементный первичный ключ
    id = Column(
        Integer, 
        primary_key=True, 
        autoincrement=True,
        doc="Автоинкрементный идентификатор записи"
    )
    
    # Время измерения (с таймзоной Moscow Time)
    time = Column(
        DateTime(timezone=True),  # Важно: timezone=True для Moscow Time
        nullable=False, 
        doc="Временная метка измерения в Moscow Time (+03:00)"
    )
    
    # ID точки замера (обязательное поле)
    point_id = Column(
        Integer, 
        nullable=False, 
        doc="ID точки замера (внешний ключ к measurement_points)"
    )
    
    # Значение температуры точки росы
    dew_point_value = Column(
        Numeric(10, 3),
        nullable=True,
        doc="Температура точки росы в °C"
    )
    
    # Значение расхода газа
    gas_flow_value = Column(
        Numeric(15, 3),
        nullable=True,
        doc="Расход газа в м³/ч"
    )
    
    # Рассчитанное влагосодержание (обязательное поле)
    moisture_content = Column(
        Numeric(15, 6),
        nullable=False, 
        doc="Рассчитанное влагосодержание в мг/м³"
    )
    
    # Нормативное влагосодержание по ОСТ
    moisture_content_ost = Column(
        Numeric(15, 6),
        nullable=True,  # Может быть NULL для старых записей
        doc="Нормативное влагосодержание по ОСТ СТО Газпром 089-2010 в мг/м³"
    )
    
    # Разница между фактическим и нормативным влагосодержанием
    moisture_difference = Column(
        Numeric(15, 6),
        nullable=True,
        doc="Разница между фактическим и нормативным влагосодержанием в мг/м³"
    )
    
    # Масса воды в газе
    water_mass = Column(
        Numeric(15, 6),
        nullable=True,
        doc="Масса воды в газе в кг. NULL если нет данных о расходе"
    )
    
    # Нормативная температура точки росы по ОСТ
    dew_point_ost = Column(
        Numeric(10, 3),
        nullable=True,
        doc="Нормативная ТТР по ОСТ: -14°C (лето), -20°C (зима)"
    )
    
    # Сезон
    season = Column(
        String(10),
        nullable=True,
        doc="Сезон: 'summer' (15 апреля - 15 октября) или 'winter'"
    )
    
    # Составной уникальный ключ (время + точка замера)
    __table_args__ = (
        UniqueConstraint('time', 'point_id', name='uq_time_point'),
    )
    
    # Метод для удобного представления объекта
    def __repr__(self):
        return f"<HumidityCalculation(id={self.id}, point_id={self.point_id}, time={self.time})>"
    
    # Метод для преобразования в словарь (с таймзоной)
    def to_dict(self):
        # Время возвращаем как строку ISO с таймзоной
        time_str = self.time.isoformat() if self.time else None
        
        return {
            'id': self.id,
            'time': time_str,  # ISO строка с таймзоной
            'point_id': self.point_id,
            'dew_point': float(self.dew_point_value) if self.dew_point_value is not None else None,
            'gas_flow': float(self.gas_flow_value) if self.gas_flow_value is not None else None,
            'moisture_content': float(self.moisture_content) if self.moisture_content is not None else None,
            'moisture_content_ost': float(self.moisture_content_ost) if self.moisture_content_ost is not None else None,
            'moisture_difference': float(self.moisture_difference) if self.moisture_difference is not None else None,
            'water_mass': float(self.water_mass) if self.water_mass is not None else None,
            'dew_point_ost': float(self.dew_point_ost) if self.dew_point_ost is not None else None,
            'season': self.season
        }