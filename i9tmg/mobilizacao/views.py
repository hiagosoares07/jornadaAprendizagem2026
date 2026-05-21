from io import BytesIO

from django.contrib import messages
from django.http import HttpResponse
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
        return "Preencha os campos obrigatorios antes de salvar."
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
        audit(AuditEntry.ACTION_DELETE, f'Viagem "{title}" excluida', trip)
        trip.delete()
        messages.success(request, "Viagem excluida com sucesso.")
    return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")


def step_toggle(request, trip_id, step_id):
    if request.method == "POST":
        toggle_step(trip_id, step_id)
    return redirect(reverse("mobilizacao:dashboard") + "?tab=mobilizacao")


def export_excel(request):
    headers = [
        "Titulo",
        "Funcionario",
        "Origem",
        "Destino",
        "Data de partida",
        "Previsao de chegada",
        "Etapas",
        "Progresso (%)",
        "Status",
        "Observacoes",
    ]
    rows = []
    for trip in Trip.objects.prefetch_related("steps").order_by("-created_at"):
        total = trip.steps.count()
        done = trip.steps.filter(done=True).count()
        rows.append([
            trip.title,
            trip.driver,
            trip.origin,
            trip.destination,
            trip.departure_date.strftime("%d/%m/%Y"),
            trip.arrival_date.strftime("%d/%m/%Y"),
            ", ".join(step.label for step in trip.steps.all()),
            trip.progress_percent,
            STATUS_LABELS[trip.status],
            trip.notes or "",
        ])

    try:
        from openpyxl import Workbook
    except ImportError:
        payload = build_xlsx(headers, rows)
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Viagens"
        ws.append(headers)

        for row in rows:
            ws.append(row)
        output = BytesIO()
        wb.save(output)
        payload = output.getvalue()
    audit(AuditEntry.ACTION_EXPORT, "Exportacao Excel gerada")
    response = HttpResponse(
        payload,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="i9-mobilizacao-viagens.xlsx"'
    return response


def export_pdf(request):
    headers = [
        "Titulo",
        "Funcionario",
        "Origem",
        "Destino",
        "Data de partida",
        "Previsao de chegada",
        "Etapas",
        "Progresso",
        "Status",
        "Observacoes",
    ]
    rows = []
    for trip in Trip.objects.prefetch_related("steps").order_by("-created_at"):
        rows.append([
            trip.title,
            trip.driver,
            trip.origin,
            trip.destination,
            trip.departure_date.strftime("%d/%m/%Y"),
            trip.arrival_date.strftime("%d/%m/%Y"),
            ", ".join(step.label for step in trip.steps.all()),
            f"{trip.progress_percent}%",
            STATUS_LABELS[trip.status],
            trip.notes or "",
        ])

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError:
        payload = build_pdf(
            "i9 Mobilizacao - Relatorio de Viagens",
            timezone.localtime().strftime("%d/%m/%Y %H:%M"),
            headers,
            rows,
        )
    else:
        output = BytesIO()
        doc = SimpleDocTemplate(output, pagesize=landscape(A4), rightMargin=24, leftMargin=24, topMargin=24, bottomMargin=24)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph("i9 Mobilizacao - Relatorio de Viagens", styles["Title"]),
            Paragraph(f"Gerado em {timezone.localtime():%d/%m/%Y %H:%M}", styles["Normal"]),
            Spacer(1, 14),
        ]
        data = [headers] + rows

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.Color(30 / 255, 64 / 255, 175 / 255)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(245 / 255, 247 / 255, 250 / 255)]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 7),
        ]))
        elements.append(table)
        doc.build(elements)
        payload = output.getvalue()
    audit(AuditEntry.ACTION_EXPORT, "Exportacao PDF gerada")
    response = HttpResponse(payload, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="i9-mobilizacao-relatorio.pdf"'
    return response


def audit_clear(request):
    if request.method == "POST":
        AuditEntry.objects.all().delete()
        messages.success(request, "Historico de auditoria limpo.")
    return redirect(reverse("mobilizacao:dashboard") + "?tab=auditoria")
