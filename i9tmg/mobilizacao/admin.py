from django.contrib import admin

from .models import AuditEntry, Trip, TripStep


class TripStepInline(admin.TabularInline):
    model = TripStep
    extra = 0


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ("title", "driver", "origin", "destination", "departure_date", "created_at")
    search_fields = ("title", "driver", "origin", "destination")
    inlines = [TripStepInline]


@admin.register(AuditEntry)
class AuditEntryAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "action", "trip_title", "details")
    list_filter = ("action",)
    search_fields = ("trip_title", "details")
    readonly_fields = ("id", "timestamp", "action", "trip", "trip_title", "details")
