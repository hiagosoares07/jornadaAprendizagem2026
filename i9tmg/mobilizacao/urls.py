from django.urls import path

from . import views

app_name = "mobilizacao"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("viagens/criar/", views.trip_create, name="trip_create"),
    path("viagens/<str:trip_id>/editar/", views.trip_update, name="trip_update"),
    path("viagens/<str:trip_id>/excluir/", views.trip_delete, name="trip_delete"),
    path("viagens/<str:trip_id>/etapas/<str:step_id>/toggle/", views.step_toggle, name="step_toggle"),
    path("exportar/excel/", views.export_excel, name="export_excel"),
    path("exportar/pdf/", views.export_pdf, name="export_pdf"),
    path("auditoria/limpar/", views.audit_clear, name="audit_clear"),
]
