from typing import List, Dict, Any, Optional
import pandas as pd
from datetime import datetime
import uuid
import os
import tempfile
from sqlalchemy.ext.asyncio import AsyncSession
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape, portrait
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm, inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_ORIENT
import traceback
from app.services.data_service import data_service
from app.services.database_service import database_service
# Сервис генерации отчётов по влагосодержанию газа
class ReportService:
    def __init__(self):
        self.reports_dir = "reports"
        os.makedirs(self.reports_dir, exist_ok=True)
        # Регистрация русского шрифта для PDF
        self._register_russian_fonts()
    # Регистрация русских шрифтов для PDF
    def _register_russian_fonts(self):
        try:
            # Попытка найти стандартные шрифты с поддержкой кириллицы
            font_paths = [
                'C:/Windows/Fonts/arial.ttf',  # Windows
                'C:/Windows/Fonts/tahoma.ttf',  # Windows
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',  # Linux
                '/System/Library/Fonts/Arial.ttf',  # Mac
            ]
            for font_path in font_paths:
                if os.path.exists(font_path):
                    pdfmetrics.registerFont(TTFont('Arial', font_path))
                    pdfmetrics.registerFont(TTFont('Arial-Bold', font_path))
                    break
            else:
                # Используем стандартный шрифт если русский не найден
                print("Русский шрифт не найден, используем стандартный")
        except:
            print("Не удалось зарегистрировать русский шрифт")
    # Основной метод генерации отчета
    async def generate_report(
        self,
        db: AsyncSession,
        format: str,
        start_date: datetime,
        end_date: datetime,
        point_ids: List[int],
        title: Optional[str] = None
    ) -> Dict[str, Any]:
        # Получение информации о точках (с ID параметров!)
        points_info = []
        for point_id in point_ids:
            point_data = await database_service.get_point_parameters(db, point_id)
            if point_data:
                points_info.append(point_data)
        if not points_info:
            raise ValueError("Не найдены данные по выбранным точкам")
        print(f"Получено информации о {len(points_info)} точках")
        # Получение данных для всех точек
        all_data = []
        for point_info in points_info:
            point_id = point_info['point_id']
            dew_point_id = point_info.get('dew_point_id')
            gas_volume_id = point_info.get('gas_flow_id')
            if not dew_point_id or not gas_volume_id:
                print(f"Для точки {point_id} нет ID параметров")
                continue
            try:
                df = await data_service.get_combined_data_with_calculations(
                    point_id=point_id,
                    from_time=start_date,
                    to_time=end_date,
                    aggregation_step="STEP_1H",
                    dew_point_id=dew_point_id,
                    gas_volume_id=gas_volume_id,
                    session=db
                )
                if not df.empty:
                    # Добавляем информацию о точке к данным
                    df['point_id'] = point_id
                    df['point_name'] = point_info.get('point_name', f'Точка {point_id}')
                    df['lpu_name'] = point_info.get('lpu_name', '')
                    df['gis_name'] = point_info.get('gis_name', '')
                    all_data.append(df)
                    print(f"Данные для точки {point_id} загружены: {len(df)} строк")
            except Exception as e:
                print(f"Ошибка получения данных для точки {point_id}: {e}")
                continue
        if not all_data:
            raise ValueError("Нет данных для выбранного периода и точек")
        print(f"Всего загружено данных: {sum(len(df) for df in all_data)} строк")
        # Объединение всех данных
        combined_df = pd.concat(all_data, ignore_index=True) if len(all_data) > 1 else all_data[0]
        # Генерация уникального ID отчета
        report_id = str(uuid.uuid4())
        # Создание отчета в нужном формате
        try:
            filename = self._create_report_file(
                report_id=report_id,
                format=format,
                data=combined_df,
                points_info=points_info,
                start_date=start_date,
                end_date=end_date,
                title=title
            )
        except Exception as e:
            print(f"Ошибка создания отчета: {e}")
            print(traceback.format_exc())
            raise ValueError(f"Ошибка генерации отчета: {str(e)}")
        # Возвращение информации об отчете
        file_path = os.path.join(self.reports_dir, filename)
        file_size = os.path.getsize(file_path)
        print(f"Отчет создан: {filename} ({file_size} байт)")
        return {
            "report_id": report_id,
            "filename": filename,
            "file_path": file_path,
            "file_size": file_size,
            "point_count": len(point_ids),
            "data_points": len(combined_df),
            "format": format
        }
    # Создание файла отчета в указанном формате
    def _create_report_file(
        self,
        report_id: str,
        format: str,
        data: pd.DataFrame,
        points_info: List[Dict],
        start_date: datetime,
        end_date: datetime,
        title: str
    ) -> str:
        filename = f"report_{report_id}.{format}"
        filepath = os.path.join(self.reports_dir, filename)
        print(f"Создание файла {filename}...")
        try:
            if format == "xlsx":
                self._generate_xlsx(
                    filepath=filepath,
                    data=data,
                    points_info=points_info,
                    start_date=start_date,
                    end_date=end_date,
                    title=title
                )
            elif format == "pdf":
                self._generate_pdf(
                    filepath=filepath,
                    data=data,
                    points_info=points_info,
                    start_date=start_date,
                    end_date=end_date,
                    title=title
                )
            elif format == "doc":
                self._generate_doc(
                    filepath=filepath,
                    data=data,
                    points_info=points_info,
                    start_date=start_date,
                    end_date=end_date,
                    title=title
                )
            else:
                raise ValueError(f"Неподдерживаемый формат: {format}")
        except Exception as e:
            print(f"Ошибка генерации {format} отчета: {e}")
            print(traceback.format_exc())
            raise
        print(f"Файл {filename} создан успешно")
        return filename
    # Генерация XLSX отчета с почасовыми данными
    def _generate_xlsx(
        self,
        filepath: str,
        data: pd.DataFrame,
        points_info: List[Dict],
        start_date: datetime,
        end_date: datetime,
        title: str
    ):
        if data.empty:
            raise ValueError("Нет данных для отчета")
        # Проверка, что есть точки
        if not points_info:
            raise ValueError("Нет информации о точках")
        print(f"Генерация XLSX: {len(data)} строк, {len(points_info)} точек")
        # Создание копии данных для обработки
        df_to_export = data.copy()
        # Обработка времени
        if 'momentBeginInterval' in df_to_export.columns:
            # Преобразование в datetime если это строка
            if not pd.api.types.is_datetime64_any_dtype(df_to_export['momentBeginInterval']):
                df_to_export['momentBeginInterval'] = pd.to_datetime(
                    df_to_export['momentBeginInterval'], 
                    errors='coerce'
                )
            # Удаление таймзон если они есть
            try:
                if df_to_export['momentBeginInterval'].dt.tz is not None:
                    df_to_export['momentBeginInterval'] = df_to_export['momentBeginInterval'].dt.tz_localize(None)
            except:
                pass
        # Сортировка по времени
        if 'momentBeginInterval' in df_to_export.columns:
            df_to_export = df_to_export.sort_values('momentBeginInterval')
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Основной лист с данными
            self._create_main_data_sheet(writer, df_to_export, points_info, start_date, end_date)
            # Сводные данные
            summary_data = self._create_summary_data(df_to_export, points_info, start_date, end_date)
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Сводка', index=False)
            # Отдельные листы данных
            for point_info in points_info:
                point_id = point_info['point_id']
                point_data = df_to_export[df_to_export['point_id'] == point_id]
                if not point_data.empty:
                    point_name = point_info.get('point_name_cyrillic') or point_info.get('point_name', f'Точка_{point_id}')
                    sheet_name = self._truncate_sheet_name(point_name)
                    # Выбор нужных колонок
                    point_columns = [
                        'momentBeginInterval', 'dew_point', 'moisture_content', 
                        'gas_flow', 'water_mass', 'moisture_content_ost',
                        'moisture_difference', 'dew_point_ost', 'season'
                    ]
                    available_columns = [col for col in point_columns if col in point_data.columns]
                    point_data_to_export = point_data[available_columns].copy()
                    # Форматирование даты
                    if 'momentBeginInterval' in point_data_to_export.columns:
                        point_data_to_export['Дата/Время'] = point_data_to_export['momentBeginInterval'].apply(
                            lambda x: x.strftime('%d.%m.%Y %H:%M') if pd.notnull(x) else ''
                        )
                        point_data_to_export = point_data_to_export.drop('momentBeginInterval', axis=1)
                    point_data_to_export.to_excel(writer, sheet_name=sheet_name, index=False)
    # Создание основного листа с данными в формате
    def _create_main_data_sheet(self, writer, data: pd.DataFrame, points_info: List[Dict], 
                               start_date: datetime, end_date: datetime):
        # Получение всех уникальных временных точек
        unique_times = data['momentBeginInterval'].unique()
        unique_times = sorted(unique_times)
        # Создание списка строк
        rows = []
        for time_point in unique_times:
            time_data = data[data['momentBeginInterval'] == time_point]
            # Форматирование времени
            if pd.isna(time_point):
                time_str = ''
            else:
                try:
                    time_str = time_point.strftime('%d.%m.%Y %H:%M')
                except:
                    time_str = str(time_point)
            row = {
                'Дата/Время': time_str
            }
            # Добавление данных по каждой точке
            total_water_mass = 0
            for point_info in points_info:
                point_id = point_info['point_id']
                point_name = point_info.get('point_name_cyrillic') or point_info.get('point_name', f'Точка_{point_id}')
                point_row = time_data[time_data['point_id'] == point_id]
                if not point_row.empty:
                    point_data = point_row.iloc[0]
                    # ТТР
                    dew_point = point_data.get('dew_point')
                    row[f'{point_name} ТТР (°C)'] = f"{dew_point:.1f}" if pd.notnull(dew_point) else '-'
                    # Влага
                    moisture = point_data.get('moisture_content')
                    row[f'{point_name} Влага (мг/м³)'] = f"{moisture:.3f}" if pd.notnull(moisture) else '-'
                    # Объем
                    gas_flow = point_data.get('gas_flow')
                    row[f'{point_name} Объем (м³/ч)'] = f"{gas_flow:.0f}" if pd.notnull(gas_flow) else '-'
                    # Масса воды
                    water_mass = point_data.get('water_mass')
                    if pd.notnull(water_mass):
                        row[f'{point_name} Масса воды (кг)'] = f"{water_mass:.3f}"
                        total_water_mass += water_mass
                    else:
                        row[f'{point_name} Масса воды (кг)'] = '-'
                else:
                    # Нет данных для этой точки в это время
                    row[f'{point_name} ТТР (°C)'] = '-'
                    row[f'{point_name} Влага (мг/м³)'] = '-'
                    row[f'{point_name} Объем (м³/ч)'] = '-'
                    row[f'{point_name} Масса воды (кг)'] = '-'
            # Итого масса воды
            row['Итого Масса воды (кг)'] = f"{total_water_mass:.3f}" if total_water_mass > 0 else '-'
            rows.append(row)
        # Создание DataFrame и сохранение
        if rows:
            main_df = pd.DataFrame(rows)
            main_df.to_excel(writer, sheet_name='Данные по точкам', index=False)
        else:
            # Если нет данных, создаем пустой лист
            empty_df = pd.DataFrame({'Сообщение': ['Нет данных для отображения']})
            empty_df.to_excel(writer, sheet_name='Данные по точкам', index=False)
    # Генерация PDF отчета с поддержкой русского языка
    def _generate_pdf(self, filepath: str, data: pd.DataFrame, points_info: List[Dict], 
                     start_date: datetime, end_date: datetime, title: str):
        if data.empty:
            raise ValueError("Нет данных для отчета")
        # Проверка, что есть точки
        if not points_info:
            raise ValueError("Нет информации о точках")
        print(f"Генерация PDF: {len(data)} строк, {len(points_info)} точек")
        # Создание копии данных для обработки
        df_to_export = data.copy()
        # Обработка времени
        if 'momentBeginInterval' in df_to_export.columns:
            # Преобразование в datetime если это строка
            if not pd.api.types.is_datetime64_any_dtype(df_to_export['momentBeginInterval']):
                df_to_export['momentBeginInterval'] = pd.to_datetime(
                    df_to_export['momentBeginInterval'], 
                    errors='coerce'
                )
            # Удаление таймзон если они есть
            try:
                if df_to_export['momentBeginInterval'].dt.tz is not None:
                    df_to_export['momentBeginInterval'] = df_to_export['momentBeginInterval'].dt.tz_localize(None)
            except:
                pass
        # Сортировка по времени
        if 'momentBeginInterval' in df_to_export.columns:
            df_to_export = df_to_export.sort_values('momentBeginInterval')
        # Создание PDF документа с БОЛЬШИМИ полями
        doc = SimpleDocTemplate(
            filepath,
            pagesize=landscape(A4),
            rightMargin=0.5*cm,
            leftMargin=0.5*cm,
            topMargin=1*cm,
            bottomMargin=1*cm
        )
        elements = []
        styles = getSampleStyleSheet()
        # Создание стилей с русским шрифтом
        try:
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Normal'],
                fontName='Arial-Bold',
                fontSize=14,
                spaceAfter=20,
                alignment=1  # Центрирование
            )
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontName='Arial',
                fontSize=9,
                spaceAfter=10
            )
            small_style = ParagraphStyle(
                'CustomSmall',
                parent=styles['Normal'],
                fontName='Arial',
                fontSize=7,
                spaceAfter=5
            )
        except:
            # Если русский шрифт не зарегистрирован, используем стандартный
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=14,
                spaceAfter=20,
                alignment=1
            )
            normal_style = styles['Normal']
            small_style = styles['Normal']
        # Заголовок отчета
        title_text = f"Отчет по влагосодержанию газа"
        elements.append(Paragraph(title_text, title_style))
        # Период
        period_text = f"Период: {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}"
        elements.append(Paragraph(period_text, normal_style))
        # Точки замера
        points_text = f"Точки замера: {len(points_info)} шт."
        elements.append(Paragraph(points_text, normal_style))
        elements.append(Spacer(1, 10))
        # Получение всех уникальных временных точек (ограничение 20 строками для читаемости)
        unique_times = df_to_export['momentBeginInterval'].unique()[:20]
        unique_times = sorted(unique_times)
        if not unique_times:
            simple_text = "Нет данных для отображения"
            elements.append(Paragraph(simple_text, normal_style))
        else:
            # Создание заголовка таблицы
            table_data = []
            header = ['Дата/Время', 'Итого\nкг']
            # Добавление колонки для каждой точки с проверкой (макс 2 точки для читаемости)
            max_points = min(2, len(points_info))
            print(f"PDF таблица: {max_points} точек, {len(unique_times)} временных точек")
            if max_points == 0:
                # Если нет точек, создаем простой отчет
                simple_text = "Нет данных о точках для отображения в таблице"
                elements.append(Paragraph(simple_text, normal_style))
            else:
                for i in range(max_points):
                    # БЕЗОПАСНЫЙ ДОСТУП К ИНДЕКСУ
                    if i < len(points_info):
                        point_info = points_info[i]
                        point_name = point_info.get('point_name_cyrillic') or point_info.get('point_name', f'Точка {point_info["point_id"]}')
                        # Укороченные заголовки
                        header.extend([
                            f'{point_name[:15]}\nТТР',
                            f'{point_name[:15]}\nВлага',
                            f'{point_name[:15]}\nОбъем',
                            f'{point_name[:15]}\nМасса'
                        ])
                table_data.append(header)
                # Добавление строк данных с меньшим шрифтом
                for time_point in unique_times:
                    time_data = df_to_export[df_to_export['momentBeginInterval'] == time_point]
                    # Форматирование времени
                    if pd.isna(time_point):
                        time_str = ''
                    else:
                        try:
                            time_str = time_point.strftime('%d.%m.%Y\n%H:%M')
                        except:
                            time_str = str(time_point)
                    row = [time_str]
                    # Итого масса воды
                    total_water_mass = 0
                    # Данные по точкам
                    for i in range(max_points):
                        # Безопасный доступ к индексу
                        if i < len(points_info):
                            point_info = points_info[i]
                            point_id = point_info['point_id']
                            point_row = time_data[time_data['point_id'] == point_id]
                            if not point_row.empty:
                                point_data = point_row.iloc[0]
                                # ТТР
                                dew_point = point_data.get('dew_point')
                                row.append(f"{dew_point:.1f}" if pd.notnull(dew_point) else '-')
                                # Влага
                                moisture = point_data.get('moisture_content')
                                row.append(f"{moisture:.1f}" if pd.notnull(moisture) else '-')
                                # Объем
                                gas_flow = point_data.get('gas_flow')
                                row.append(f"{gas_flow:.0f}" if pd.notnull(gas_flow) else '-')
                                # Масса воды
                                water_mass = point_data.get('water_mass')
                                if pd.notnull(water_mass):
                                    row.append(f"{water_mass:.1f}")
                                    total_water_mass += water_mass
                                else:
                                    row.append('-')
                            else:
                                row.extend(['-', '-', '-', '-'])
                    row.insert(1, f"{total_water_mass:.1f}" if total_water_mass > 0 else '-')
                    table_data.append(row)
                # Создание таблицы с учетом ширины колонок
                col_widths = [3*cm]  # Дата/Время
                col_widths.append(2*cm)  # Итого
                # Ширины для данных точек
                for _ in range(max_points):
                    col_widths.extend([1.5*cm, 1.5*cm, 1.5*cm, 1.5*cm])
                try:
                    table = Table(table_data, colWidths=col_widths, repeatRows=1)
                    # Применение стилей таблицы
                    style = TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),  # Синий фон заголовка
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Arial-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 8),
                        ('FONTNAME', (0, 1), (-1, -1), 'Arial'),
                        ('FONTSIZE', (0, 1), (-1, -1), 7),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                        ('TOPPADDING', (0, 0), (-1, 0), 6),
                        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
                        ('TOPPADDING', (0, 1), (-1, -1), 4),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                        ('BOX', (0, 0), (-1, -1), 1, colors.black),
                    ])
                    # Добавление чередующихся цветов строк
                    for i in range(1, len(table_data)):
                        if i % 2 == 0:
                            bg_color = colors.HexColor('#D9E1F2')  # Светло-синий
                        else:
                            bg_color = colors.HexColor('#EDEDED')  # Светло-серый
                        style.add('BACKGROUND', (0, i), (-1, i), bg_color)
                    table.setStyle(style)
                    elements.append(table)
                except Exception as e:
                    print(f"Ошибка создания PDF таблицы: {e}")
                    error_text = f"Ошибка создания таблицы: {str(e)}"
                    elements.append(Paragraph(error_text, normal_style))
        elements.append(Spacer(1, 10))
        # Примечание
        note_text = f"Всего записей: {len(df_to_export)}. Отчет сгенерирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        elements.append(Paragraph(note_text, small_style))
        # Сборка документа
        try:
            doc.build(elements)
        except Exception as e:
            print(f"Ошибка сборки PDF: {e}")
            raise
    # Генерация DOC отчета с альбомной ориентацией
    def _generate_doc(self, filepath: str, data: pd.DataFrame, points_info: List[Dict],
                     start_date: datetime, end_date: datetime, title: str):
        if data.empty:
            raise ValueError("Нет данных для отчета")
        # Проверка, что есть точки
        if not points_info:
            raise ValueError("Нет информации о точках")
        print(f"Генерация DOC: {len(data)} строк, {len(points_info)} точек")
        # Создание копии данных для обработки
        df_to_export = data.copy()
        # Обработка времени
        if 'momentBeginInterval' in df_to_export.columns:
            # Преобразование в datetime если это строка
            if not pd.api.types.is_datetime64_any_dtype(df_to_export['momentBeginInterval']):
                df_to_export['momentBeginInterval'] = pd.to_datetime(
                    df_to_export['momentBeginInterval'], 
                    errors='coerce'
                )
            # Удаление таймзон если они есть
            try:
                if df_to_export['momentBeginInterval'].dt.tz is not None:
                    df_to_export['momentBeginInterval'] = df_to_export['momentBeginInterval'].dt.tz_localize(None)
            except:
                pass
        # Сортировка по времени
        if 'momentBeginInterval' in df_to_export.columns:
            df_to_export = df_to_export.sort_values('momentBeginInterval')
        # Создание DOC документа
        doc = Document()
        # Смена на альбомную ориентацию
        section = doc.sections[0]
        # Установка размеров страницы для альбомной ориентации
        section.page_width = Cm(29.7)  # A4 ширина (альбомная)
        section.page_height = Cm(21.0)  # A4 высота (альбомная)
        # Установка поля
        section.left_margin = Cm(1)
        section.right_margin = Cm(1)
        section.top_margin = Cm(1.5)
        section.bottom_margin = Cm(1.5)
        # Заголовок
        title_text = f"Отчет по влагосодержанию газа"
        title_para = doc.add_heading(title_text, 0)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Период
        period_text = f"Период: {start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}"
        period_para = doc.add_paragraph(period_text)
        period_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Точки замера
        points_text = f"Точки замера: {len(points_info)} шт."
        points_para = doc.add_paragraph(points_text)
        points_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # Пустая строка перед таблицей
        doc.add_paragraph()
        # Ограничение количества точек и строк для читаемости
        max_points = min(3, len(points_info))
        max_rows = 30
        print(f"📋 DOC таблица: {max_points} точек, макс {max_rows} строк")
        # Получение данных для таблицы
        unique_times = df_to_export['momentBeginInterval'].unique()[:max_rows]
        unique_times = sorted(unique_times)
        # Создание таблицы только если есть точки и данные
        if max_points > 0 and len(unique_times) > 0:
            # Количество колонок: 2 (время + итого) + 4 * кол-во точек
            num_cols = 2 + (4 * max_points)
            table = doc.add_table(rows=1, cols=num_cols)
            table.style = 'Table Grid'
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            # Настройка ширины колонок
            widths = [Cm(2.5)]  # Дата/Время
            widths.append(Cm(1.5))  # Итого
            for _ in range(max_points):
                widths.extend([Cm(1.5), Cm(1.5), Cm(1.5), Cm(1.5)])
            for i, width in enumerate(widths):
                table.columns[i].width = width
            # Заголовок таблицы
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = 'Дата/Время'
            hdr_cells[1].text = 'Итого\nкг'
            # Вертикальное выравнивание для заголовка
            for cell in hdr_cells:
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                paragraph = cell.paragraphs[0]
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                # Проверка наличие runs перед доступом
                if paragraph.runs:
                    run = paragraph.runs[0]
                    run.font.bold = True
                    run.font.size = Pt(9)
                else:
                    # Если нет runs, создаем новый
                    run = paragraph.add_run()
                    run.font.bold = True
                    run.font.size = Pt(9)
            col_idx = 2
            for i in range(max_points):
                # Безопасный доступ к индексу
                if i < len(points_info):
                    point_info = points_info[i]
                    point_name = point_info.get('point_name_cyrillic') or point_info.get('point_name', f'Т{point_info["point_id"]}')
                    # Укороченные заголовки
                    hdr_cells[col_idx].text = f'{point_name}\nТТР'
                    hdr_cells[col_idx + 1].text = f'{point_name}\nВлага'
                    hdr_cells[col_idx + 2].text = f'{point_name}\nОбъем'
                    hdr_cells[col_idx + 3].text = f'{point_name}\nМасса'
                    col_idx += 4
            # Данные
            for time_point in unique_times:
                time_data = df_to_export[df_to_export['momentBeginInterval'] == time_point]
                # Форматирование времени
                if pd.isna(time_point):
                    time_str = ''
                else:
                    try:
                        time_str = time_point.strftime('%d.%m.%Y\n%H:%M')
                    except:
                        time_str = str(time_point)
                # Добавление строки
                row_cells = table.add_row().cells
                # Настройка выравнивания для всех ячеек строки
                for cell in row_cells:
                    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    paragraph = cell.paragraphs[0]
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    # Проверка наличия runs перед доступом
                    if paragraph.runs:
                        for run in paragraph.runs:
                            run.font.size = Pt(8)
                row_cells[0].text = time_str
                # Итого масса воды
                total_water_mass = 0
                # Данные по точкам
                col_idx = 2
                for i in range(max_points):
                    # Безопасный доступ к индексу
                    if i < len(points_info):
                        point_info = points_info[i]
                        point_id = point_info['point_id']
                        point_row = time_data[time_data['point_id'] == point_id]
                        if not point_row.empty:
                            point_data = point_row.iloc[0]
                            # ТТР
                            dew_point = point_data.get('dew_point')
                            row_cells[col_idx].text = f"{dew_point:.1f}" if pd.notnull(dew_point) else '-'
                            # Влага
                            moisture = point_data.get('moisture_content')
                            row_cells[col_idx + 1].text = f"{moisture:.1f}" if pd.notnull(moisture) else '-'
                            # Объем
                            gas_flow = point_data.get('gas_flow')
                            row_cells[col_idx + 2].text = f"{gas_flow:.0f}" if pd.notnull(gas_flow) else '-'
                            # Масса воды
                            water_mass = point_data.get('water_mass')
                            if pd.notnull(water_mass):
                                row_cells[col_idx + 3].text = f"{water_mass:.1f}"
                                total_water_mass += water_mass
                            else:
                                row_cells[col_idx + 3].text = '-'
                        else:
                            row_cells[col_idx].text = '-'
                            row_cells[col_idx + 1].text = '-'
                            row_cells[col_idx + 2].text = '-'
                            row_cells[col_idx + 3].text = '-'
                    col_idx += 4
                row_cells[1].text = f"{total_water_mass:.1f}" if total_water_mass > 0 else '-'
        # Примечание
        doc.add_paragraph()
        note_para = doc.add_paragraph()
        note_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        note_text = f"Всего записей: {len(df_to_export)}. Отчет сгенерирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        note_run = note_para.add_run(note_text)
        note_run.italic = True
        note_run.font.size = Pt(9)
        # Сохранение документа
        try:
            doc.save(filepath)
        except Exception as e:
            print(f"Ошибка сохранения DOC: {e}")
            raise
    # Создание сводных данных для отчета
    def _create_summary_data(
        self,
        data: pd.DataFrame,
        points_info: List[Dict],
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict]:
        summary = []
        for point_info in points_info:
            point_id = point_info['point_id']
            point_data = data[data['point_id'] == point_id]
            if not point_data.empty:
                summary.append({
                    'Точка': point_info.get('point_name', f'Точка {point_id}'),
                    'ЛПУ': point_info.get('lpu_name', ''),
                    'ГИС': point_info.get('gis_name', ''),
                    'Период': f"{start_date.strftime('%d.%m.%Y')} - {end_date.strftime('%d.%m.%Y')}",
                    'Количество записей': len(point_data),
                    'Среднее влагосодержание': point_data['moisture_content'].mean(),
                    'Макс. влагосодержание': point_data['moisture_content'].max(),
                    'Мин. влагосодержание': point_data['moisture_content'].min(),
                    'Общий объем газа': point_data['gas_flow'].sum() if 'gas_flow' in point_data else 0,
                    'Общая масса воды': point_data['water_mass'].sum() if 'water_mass' in point_data else 0
                })
        return summary
    # Обрезание названия листа Excel до допустимой длины
    def _truncate_sheet_name(self, name: str, max_length: int = 31) -> str:
        """Обрезает название листа Excel до допустимой длины (макс 31 символ)"""
        if len(name) <= max_length:
            return name
        return name[:max_length]
# Создание экземпляра сервиса
report_service = ReportService()