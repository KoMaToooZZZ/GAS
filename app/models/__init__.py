# app/models/__init__.py
# Делаем модели доступными через app.models

# 1. Импортируем базовый класс
from .models import Base

# 2. Импортируем все модели
from .models import MeasurementPoint, HumidityCalculation

# 3. Список всех моделей для удобного импорта
__all__ = ['Base', 'MeasurementPoint', 'HumidityCalculation']