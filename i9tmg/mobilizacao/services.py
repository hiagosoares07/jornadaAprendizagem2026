from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import AuditEntry, Trip, TripStep


DEFAULT_STEPS = [
    "Documentacao verificada",
    "Veiculo inspecionado",
    "Carga conferida",
    "Motorista a caminho",
    "Em transito",
    "Entrega concluida",
]

STATUS_LABELS = {
    "sem_etapas": "Sem etapas",
    "em_andamento": "Em andamento",
    "concluida": "Concluida",
}


def audit(action, details, trip=None):
    AuditEntry.objects.create(
        action=action,
        trip=trip,
        trip_title=trip.title if trip else "",
        details=details,
    )
    excess_ids = list(AuditEntry.objects.order_by("-timestamp").values_list("id", flat=True)[500:])
    if excess_ids:
        AuditEntry.objects.filter(id__in=excess_ids).delete()


def search_trips(query):
    q = (query or "").strip()
    trips = Trip.objects.prefetch_related("steps").all()
    if q:
        trips = trips.filter(
            Q(title__icontains=q)
            | Q(driver__icontains=q)
            | Q(origin__icontains=q)
            | Q(destination__icontains=q)
        )
    return trips.order_by("-created_at")


def get_stats(trips):
    trip_list = list(trips)
    total = len(trip_list)
    done = len([trip for trip in trip_list if trip.status == "concluida"])
    return {
        "total": total,
        "active": total - done,
        "done": done,
    }


def parse_steps(post_data):
    labels = [label.strip() for label in post_data.getlist("steps") if label.strip()]
    return labels or DEFAULT_STEPS


@transaction.atomic
def create_trip(post_data):
    trip = Trip.objects.create(
        title=post_data.get("title", "").strip(),
        driver=post_data.get("driver", "").strip(),
        vehicle=post_data.get("vehicle", "").strip(),
        origin=post_data.get("origin", "").strip(),
        destination=post_data.get("destination", "").strip(),
        departure_date=post_data.get("departure_date"),
        notes=post_data.get("notes", "").strip(),
    )
    for order, label in enumerate(parse_steps(post_data)):
        TripStep.objects.create(trip=trip, label=label, order=order)
    audit(AuditEntry.ACTION_CREATE, f'Viagem "{trip.title}" criada', trip)
    return trip


@transaction.atomic
def update_trip(trip, post_data):
    old_title = trip.title
    trip.title = post_data.get("title", "").strip()
    trip.driver = post_data.get("driver", "").strip()
    trip.vehicle = post_data.get("vehicle", "").strip()
    trip.origin = post_data.get("origin", "").strip()
    trip.destination = post_data.get("destination", "").strip()
    trip.departure_date = post_data.get("departure_date")
    trip.notes = post_data.get("notes", "").strip()
    trip.save()

    existing_steps = {step.id: step for step in trip.steps.all()}
    received_ids = post_data.getlist("step_ids")
    received_labels = post_data.getlist("steps")
    kept_ids = []

    for order, label in enumerate(received_labels):
        label = label.strip()
        if not label:
            continue
        step_id = received_ids[order] if order < len(received_ids) else ""
        if step_id and step_id in existing_steps:
            step = existing_steps[step_id]
            step.label = label
            step.order = order
            step.save(update_fields=["label", "order"])
            kept_ids.append(step.id)
        else:
            step = TripStep.objects.create(trip=trip, label=label, order=order)
            kept_ids.append(step.id)

    trip.steps.exclude(id__in=kept_ids).delete()
    audit(AuditEntry.ACTION_UPDATE, f'Viagem "{old_title}" atualizada', trip)
    return trip


def toggle_step(trip_id, step_id):
    step = TripStep.objects.select_related("trip").get(id=step_id, trip_id=trip_id)
    step.done = not step.done
    step.completed_at = timezone.now() if step.done else None
    step.save(update_fields=["done", "completed_at"])
    audit(
        AuditEntry.ACTION_STEP_TOGGLE,
        f'Etapa "{step.label}" {"concluida" if step.done else "reaberta"}',
        step.trip,
    )
    return step
