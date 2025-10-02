from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    PageBreak,
    Image,
)
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import datetime
import io
import os
import tempfile


class PDFGenerator:
    def __init__(self, language="ru"):
        self.language = language
        # Register Unicode font for Cyrillic and Polish support
        try:
            # Try to use DejaVu Sans for full Unicode support
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont("DejaVuSans", font_path))
                self.font_name = "DejaVuSans"
            else:
                # Fallback to default font
                self.font_name = "Helvetica"
        except:
            self.font_name = "Helvetica"
        self.translations = {
            "ru": {
                "title": "Производственный отчёт",
                "generated": "Сформировано",
                "summary": "Сводка",
                "total_records": "Всего записей",
                "total_wet": "Общий мокрый вес",
                "total_dry": "Общий сухой вес",
                "sections": "Секций",
                "data_table": "Таблица данных",
                "tasks_section": "Задачи",
                "analytics": "Аналитика",
                "page": "Стр.",
                "number": "№",
                "section": "Секция",
                "wet_net": "Мокрый нетто",
                "dry_net": "Сухой нетто",
                "color": "Цвет",
                "container": "Контейнер",
                "status": "Статус",
                "priority": "Приоритет",
                "deadline": "Срок",
                "task_title": "Задача",
            },
            "pl": {
                "title": "Raport produkcyjny",
                "generated": "Wygenerowano",
                "summary": "Podsumowanie",
                "total_records": "Liczba rekordów",
                "total_wet": "Mokra waga (suma)",
                "total_dry": "Sucha waga (suma)",
                "sections": "Sekcje (unikalne)",
                "data_table": "Tabela danych",
                "tasks_section": "Zadania",
                "analytics": "Wykresy",
                "page": "Str.",
                "number": "Nr",
                "section": "Sekcja",
                "wet_net": "Mokre netto",
                "dry_net": "Suche netto",
                "color": "Kolor",
                "container": "Pojemnik",
                "status": "Status",
                "priority": "Priorytet",
                "deadline": "Termin",
                "task_title": "Zadanie",
            },
        }

    def get_text(self, key):
        """Get translated text"""
        return self.translations.get(self.language, {}).get(key, key)

    def generate_report(
        self,
        data,
        summary_stats,
        tasks=None,
        include_summary=True,
        include_table=True,
        include_tasks=True,
        chart_images=None,
    ):
        """Generate PDF report"""
        buffer = io.BytesIO()

        # Create PDF document
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=30,
            leftMargin=30,
            topMargin=30,
            bottomMargin=30,
        )

        # Container for PDF elements
        elements = []
        styles = getSampleStyleSheet()

        # Custom styles with Unicode font
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontName=self.font_name,
            fontSize=24,
            textColor=colors.HexColor("#21808D"),
            spaceAfter=30,
            alignment=TA_CENTER,
        )

        heading_style = ParagraphStyle(
            "CustomHeading",
            parent=styles["Heading2"],
            fontName=self.font_name,
            fontSize=16,
            textColor=colors.HexColor("#21808D"),
            spaceAfter=12,
            spaceBefore=12,
        )

        normal_style = ParagraphStyle(
            "CustomNormal",
            parent=styles["Normal"],
            fontName=self.font_name,
            fontSize=11,
            textColor=colors.black,
        )

        # Title
        title = Paragraph(self.get_text("title"), title_style)
        elements.append(title)

        # Generated date
        generated_text = f"{self.get_text('generated')}: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"
        generated_para = Paragraph(generated_text, normal_style)
        elements.append(generated_para)
        elements.append(Spacer(1, 20))

        # Summary section
        if include_summary and summary_stats:
            summary_heading = Paragraph(self.get_text("summary"), heading_style)
            elements.append(summary_heading)

            summary_data = [
                [
                    self.get_text("total_records"),
                    str(summary_stats.get("total_records", 0)),
                ],
                [
                    self.get_text("total_wet"),
                    f"{summary_stats.get('total_wet', 0):.1f}",
                ],
                [
                    self.get_text("total_dry"),
                    f"{summary_stats.get('total_dry', 0):.1f}",
                ],
                [
                    self.get_text("sections"),
                    str(summary_stats.get("unique_sections", 0)),
                ],
            ]

            summary_table = Table(summary_data, colWidths=[4 * inch, 2 * inch])
            summary_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F5F5F5")),
                        ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
                        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                        ("FONTNAME", (0, 0), (0, -1), self.font_name),
                        ("FONTSIZE", (0, 0), (-1, -1), 11),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#CCCCCC")),
                    ]
                )
            )

            elements.append(summary_table)
            elements.append(Spacer(1, 20))

        # Chart images
        if chart_images:
            analytics_heading = Paragraph(self.get_text("analytics"), heading_style)
            elements.append(analytics_heading)

            for chart_path in chart_images:
                if os.path.exists(chart_path):
                    img = Image(chart_path, width=5 * inch, height=3 * inch)
                    elements.append(img)
                    elements.append(Spacer(1, 12))

            elements.append(Spacer(1, 20))

        # Data table
        if include_table and data is not None and not data.empty:
            table_heading = Paragraph(self.get_text("data_table"), heading_style)
            elements.append(table_heading)

            # Prepare table data
            table_data = [
                [
                    self.get_text("number"),
                    self.get_text("section"),
                    self.get_text("wet_net"),
                    self.get_text("dry_net"),
                    self.get_text("color"),
                    self.get_text("container"),
                ]
            ]

            # Add rows (limit to first 50 for space)
            for _, row in data.head(50).iterrows():
                table_data.append(
                    [
                        str(row.get("Nr", "")),
                        str(row.get("Sekcja", "")),
                        f"{row.get('Mokre_netto', 0):.1f}",
                        f"{row.get('Suche_netto', 0):.1f}",
                        str(row.get("Kolor", "")),
                        str(row.get("Pojemnik", "")),
                    ]
                )

            data_table = Table(
                table_data,
                colWidths=[
                    0.5 * inch,
                    1.2 * inch,
                    1.2 * inch,
                    1.2 * inch,
                    1 * inch,
                    1.2 * inch,
                ],
            )
            data_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#21808D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                        ("FONTSIZE", (0, 0), (-1, 0), 10),
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                        ("TEXTCOLOR", (0, 1), (-1, -1), colors.black),
                        ("FONTSIZE", (0, 1), (-1, -1), 9),
                        ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#CCCCCC")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#F5F5F5")],
                        ),
                    ]
                )
            )

            elements.append(data_table)
            elements.append(Spacer(1, 20))

        # Tasks section
        if include_tasks and tasks:
            tasks_heading = Paragraph(self.get_text("tasks_section"), heading_style)
            elements.append(tasks_heading)

            task_data = [
                [
                    self.get_text("status"),
                    self.get_text("priority"),
                    self.get_text("deadline"),
                    self.get_text("task_title"),
                ]
            ]

            for task in tasks[:20]:  # Limit to 20 tasks
                task_data.append(
                    [
                        str(task.get("status", "")),
                        str(task.get("priority", "")),
                        str(task.get("deadline", "")),
                        str(task.get("title", "")),
                    ]
                )

            task_table = Table(
                task_data, colWidths=[1 * inch, 1 * inch, 1.2 * inch, 3 * inch]
            )
            task_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#21808D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                        ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                        ("FONTSIZE", (0, 0), (-1, 0), 10),
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                        ("TEXTCOLOR", (0, 1), (-1, -1), colors.black),
                        ("FONTSIZE", (0, 1), (-1, -1), 9),
                        ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#CCCCCC")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#F5F5F5")],
                        ),
                    ]
                )
            )

            elements.append(task_table)

        # Build PDF
        doc.build(elements)

        # Get PDF data
        pdf_data = buffer.getvalue()
        buffer.close()

        return pdf_data
