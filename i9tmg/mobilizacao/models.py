from secrets import token_urlsafe

from django.db import models
from django.utils import timezone


def make_id():
    return token_urlsafe(10)[:20]


class Trip(models.Model):
    id = models.CharField(max_length=20, primary_key=True, default=make_id, editable=False)
    title = models.CharField(max_length=255)
    driver = models.CharField(max_length=255)
    origin = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)
    departure_date = models.DateField()
    arrival_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def progress_percent(self):
        total = self.steps.count()
        if total == 0:
            return 0
        return round((self.steps.filter(done=True).count() / total) * 100)

    @property
    def status(self):
        if not self.steps.exists():
            return "sem_etapas"
        if self.steps.filter(done=False).exists():
            return "em_andamento"
        return "concluida"


class TripStep(models.Model):
    id = models.CharField(max_length=20, primary_key=True, default=make_id, editable=False)
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="steps")
    label = models.CharField(max_length=255)
    done = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.label


class AuditEntry(models.Model):
    ACTION_CREATE = "create"
    ACTION_UPDATE = "update"
    ACTION_DELETE = "delete"
    ACTION_STEP_TOGGLE = "step_toggle"
    ACTION_EXPORT = "export"

    ACTION_CHOICES = [
        (ACTION_CREATE, "Criacao"),
        (ACTION_UPDATE, "Atualizacao"),
        (ACTION_DELETE, "Exclusao"),
        (ACTION_STEP_TOGGLE, "Etapa"),
        (ACTION_EXPORT, "Exportacao"),
    ]

    id = models.CharField(max_length=20, primary_key=True, default=make_id, editable=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    trip = models.ForeignKey(Trip, null=True, blank=True, on_delete=models.SET_NULL)
    trip_title = models.CharField(max_length=255, blank=True)
    details = models.TextField()

    class Meta:
        ordering = ["-timestamp"]
        verbose_name_plural = "audit entries"

    def __str__(self):
        return f"{self.get_action_display()} - {timezone.localtime(self.timestamp):%d/%m/%Y %H:%M}"
