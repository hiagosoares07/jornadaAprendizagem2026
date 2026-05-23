from io import BytesIO
from math import ceil
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.decorators import login_required

from .export_utils import build_pdf, build_xlsx
from .models import AuditEntry, Trip
from .services import (
    DEFAULT_STEPS,
    STATUS_LABELS,
    audit,
    create_trip,
    get_stats,
    search_trips,
    toggle_step,
    update_trip,
)


EXCEL_HEADERS = [
    "Título",
    "Funcionário",
    "Origem",
    "Destino",
    "Data de partida",
    "Previsão de chegada",
    "Etapas",
    "Progresso (%)",
    "Status",
    "Observações",
]

PDF_HEADERS = [
    "Título",
    "Funcionário",
    "Origem",
    "Destino",
    "Partida",
    "Chegada",
    "Etapas",
    "%",
    "Status",
    "Observações",
]


def _trip_export_rows():
    rows = []
    for trip in Trip.objects.prefetch_related("steps").order_by("-created_at"):
        rows.append([
            trip.title,
            trip.driver,
            trip.origin,
            trip.destination,
            trip.departure_date.strftime("%d/%m/%Y"),
            trip.arrival_date.strftime("%d/%m/%Y") if trip.arrival_date else "",
            ", ".join(step.label for step in trip.steps.all()),
            trip.progress_percent,
            STATUS_LABELS[trip.status],
            trip.notes or "",
        ])
    return rows


def _plain_text(value):
    return str(value or "")


def _estimated_line_count(value, width):
    text = _plain_text(value)
    if not text:
        return 1
    chars_per_line = max(8, int(width * 1.1))
    return sum(max(1, ceil(len(part) / chars_per_line)) for part in text.splitlines() or [""])


@login_required(login_url='login_user')
def dashboard(request):
    active_tab = request.GET.get("tab", "mobilizacao")
    query = request.GET.get("q", "")
    trips_qs = search_trips(query)
    trips = list(trips_qs)
    audits = AuditEntry.objects.select_related("trip").all()[:500]
    return render(
        request,
        "mobilizacao/dashboard.html",
        {
            "active_tab": active_tab,
            "query": query,
            "trips": trips,
            "stats": get_stats(trips),
            "audits": audits,
            "default_steps": DEFAULT_STEPS,
            "status_labels": STATUS_LABELS,
        },
    )


def validate_trip(post_data):
    required = ["title", "driver", "origin", "destination", "departure_date", "arrival_date"]
    missing = [field for field in required if not post_data.get(field, "").strip()]
    steps = [label for label in post_data.getlist("steps") if label.strip()]
    if missing:
        return "Preencha os campos obrigatórios antes de salvar."
    if not steps:
        return "Informe ao menos uma etapa para a viagem."
    return ""


def trip_create(request):
    if request.method != "POST":
        return redirect("mobilizacao:dashboard")
    error = validate_trip(request.POST)
    if error:
        messages.error(request, error)
        return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")
    create_trip(request.POST)
    messages.success(request, "Viagem criada com sucesso.")
    return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")


def trip_update(request, trip_id):
    trip = get_object_or_404(Trip.objects.prefetch_related("steps"), id=trip_id)
    if request.method != "POST":
        return redirect("mobilizacao:dashboard")
    error = validate_trip(request.POST)
    if error:
        messages.error(request, error)
        return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")
    update_trip(trip, request.POST)
    messages.success(request, "Viagem atualizada com sucesso.")
    return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")


def trip_delete(request, trip_id):
    trip = get_object_or_404(Trip, id=trip_id)
    if request.method == "POST":
        title = trip.title
        audit(AuditEntry.ACTION_DELETE, f'Viagem "{title}" excluída', trip)
        trip.delete()
        messages.success(request, "Viagem excluída com sucesso.")
    return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")


def step_toggle(request, trip_id, step_id):
    if request.method == "POST":
        step = toggle_step(trip_id, step_id)
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            trip = step.trip
            return JsonResponse({
                "done": step.done,
                "progress_percent": trip.progress_percent,
                "status": trip.status,
                "status_label": STATUS_LABELS[trip.status],
            })
    return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")


def export_excel(request):
    headers = EXCEL_HEADERS
    rows = _trip_export_rows()

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        payload = build_xlsx(headers, rows)
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Viagens"

        generated_at = timezone.localtime().strftime("%d/%m/%Y %H:%M")
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        ws["A1"] = "i9 Mobilização - Relatório de Viagens"
        ws["A1"].font = Font(color="FFFFFF", bold=True, size=15)
        ws["A1"].fill = PatternFill(start_color="1E40AF", end_color="1E40AF", fill_type="solid")
        ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 26

        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
        ws["A2"] = f"Gerado em {generated_at}"
        ws["A2"].font = Font(color="475569", italic=True)
        ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

        ws.append(headers)

        header_fill = PatternFill(start_color="1E40AF", end_color="1E40AF", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        odd_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
        even_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
        
        # Bordas completas com estilo fino
        thin_border = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1")
        )
        header_border = Border(
            left=Side(style="thin", color="FFFFFF"),
            right=Side(style="thin", color="FFFFFF"),
            top=Side(style="thin", color="FFFFFF"),
            bottom=Side(style="medium", color="1E40AF")
        )

        for cell in ws[3]:
            cell.fill = header_fill
            cell.font = header_font
            cell.border = header_border
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[3].height = 26

        for row in rows:
            ws.append(row)

        for row_index in range(4, ws.max_row + 1):
            if row_index % 2 == 0:
                fill = odd_fill
            else:
                fill = even_fill
            for col_index, cell in enumerate(ws[row_index], start=1):
                cell.fill = fill
                cell.border = thin_border
                cell.font = Font(size=10)
                # Alinhamento por tipo de coluna
                if col_index in (8, 9):  # Progresso e Status - centro
                    cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
                elif col_index in (5, 6):  # Datas - centro
                    cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
                else:  # Texto - esquerda
                    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

        ws.freeze_panes = "A4"
        ws.auto_filter.ref = f"A3:{get_column_letter(len(headers))}{ws.max_row}"

        min_widths = [14, 16, 14, 14, 16, 20, 24, 14, 16, 24]
        max_widths = [32, 30, 28, 28, 18, 22, 55, 16, 20, 60]
        final_widths = {}
        for col_index, column_cells in enumerate(ws.iter_cols(1, ws.max_column), start=1):
            values = [_plain_text(cell.value) for cell in column_cells if cell.value]
            max_length = max([len(value) for value in values] or [0])
            width = min(max(max_length + 2, min_widths[col_index - 1]), max_widths[col_index - 1])
            ws.column_dimensions[get_column_letter(col_index)].width = width
            final_widths[col_index] = width

        for row in ws.iter_rows(min_row=4, max_row=ws.max_row):
            row_height = 21
            for cell in row:
                # Colunas com potencial para texto longo: Título(1), Funcionário(2), Origem(3), Destino(4), Etapas(7), Observações(10)
                if cell.column in (1, 2, 3, 4, 7, 10):
                    lines = _estimated_line_count(cell.value, final_widths.get(cell.column, 20))
                    row_height = max(row_height, min(120, 15 * lines + 6))
            ws.row_dimensions[row[0].row].height = row_height

        output = BytesIO()
        wb.save(output)
        payload = output.getvalue()
    audit(AuditEntry.ACTION_EXPORT, "Exportação Excel gerada")
    response = HttpResponse(
        payload,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="i9-mobilizacao-viagens.xlsx"'
    return response


def export_pdf(request):
    headers = PDF_HEADERS
    rows = _trip_export_rows()
    pdf_rows = [[*row[:7], f"{row[7]}%", *row[8:]] for row in rows]

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
        import reportlab
    except ImportError:
        payload = build_pdf(
            "i9 Mobilização - Relatório de Viagens",
            timezone.localtime().strftime("%d/%m/%Y %H:%M"),
            headers,
            pdf_rows,
        )
    else:
        output = BytesIO()
        doc = SimpleDocTemplate(
            output,
            pagesize=landscape(A4),
            rightMargin=24,
            leftMargin=24,
            topMargin=24,
            bottomMargin=24,
        )
        styles = getSampleStyleSheet()
        base_font = "Helvetica"
        bold_font = "Helvetica-Bold"
        reportlab_fonts = Path(reportlab.__file__).resolve().parent / "fonts"
        regular_font = reportlab_fonts / "Vera.ttf"
        bold_font_file = reportlab_fonts / "VeraBd.ttf"
        if regular_font.exists() and bold_font_file.exists():
            pdfmetrics.registerFont(TTFont("I9Sans", str(regular_font)))
            pdfmetrics.registerFont(TTFont("I9Sans-Bold", str(bold_font_file)))
            base_font = "I9Sans"
            bold_font = "I9Sans-Bold"

        title_style = styles["Title"].clone("I9Title")
        title_style.fontName = bold_font
        title_style.textColor = colors.HexColor("#1E40AF")
        subtitle_style = styles["Normal"].clone("I9Subtitle")
        subtitle_style.fontName = base_font
        subtitle_style.textColor = colors.HexColor("#475569")
        elements = [
            Paragraph("i9 Mobilização - Relatório de Viagens", title_style),
            Paragraph(f"Gerado em {timezone.localtime():%d/%m/%Y %H:%M}", subtitle_style),
            Spacer(1, 14),
        ]

        header_style = ParagraphStyle(
            "HeaderStyle",
            parent=styles["Normal"],
            fontName=bold_font,
            fontSize=8,
            leading=9.5,
            textColor=colors.white,
            wordWrap="LTR",
            alignment=1,
        )
        cell_style = ParagraphStyle(
            "CellStyle",
            parent=styles["Normal"],
            fontName=base_font,
            fontSize=7.5,
            leading=9,
            wordWrap="LTR",
            splitLongWords=True,
        )
        centered_cell_style = cell_style.clone("CenteredCellStyle")
        centered_cell_style.alignment = 1

        data = [[Paragraph(xml_escape(h), header_style) for h in headers]]
        for row in pdf_rows:
            data.append([
                Paragraph(xml_escape(_plain_text(cell)), centered_cell_style if index in (4, 5, 7) else cell_style)
                for index, cell in enumerate(row)
            ])

        # As proporções somam 1.0 para ocupar somente a largura útil da página.
        proportions = [0.10, 0.10, 0.09, 0.09, 0.07, 0.07, 0.20, 0.045, 0.085, 0.22]
        col_widths = [doc.width * proportion for proportion in proportions]
        table = Table(data, colWidths=col_widths, repeatRows=1)

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E40AF")),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(table)
        doc.build(elements)
        payload = output.getvalue()
    audit(AuditEntry.ACTION_EXPORT, "Exportação PDF gerada")
    response = HttpResponse(payload, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="i9-mobilizacao-relatorio.pdf"'
    return response


def audit_clear(request):
    if request.method == "POST":
        AuditEntry.objects.all().delete()
        messages.success(request, "Historico de auditoria limpo.")
    return redirect(reverse("mobilizacao:dashboard") + "?tab=auditoria")
