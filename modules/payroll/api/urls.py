from django.urls import path

from . import views

urlpatterns = [
    path("payroll/me", views.me, name="payroll-me"),
    path("payroll/periods", views.periods, name="payroll-periods"),
    path("payroll/periods/<uuid:pk>", views.period_detail, name="payroll-period"),
    path("payroll/periods/<uuid:pk>/simulate", views.simulate, name="payroll-simulate"),
    path("payroll/periods/<uuid:pk>/variables", views.variables, name="payroll-variables"),
    path("payroll/periods/<uuid:pk>/import", views.import_variables, name="payroll-import"),
    path("payroll/periods/<uuid:pk>/reports/<str:name>", views.report, name="payroll-report"),
    path("payroll/periods/<uuid:pk>/<str:action>", views.period_action, name="payroll-period-action"),
    path("payroll/variables/<uuid:pk>", views.variable_delete, name="payroll-variable"),
    path("payroll/anomalies/<uuid:pk>/acknowledge", views.acknowledge, name="payroll-acknowledge"),
    path("payroll/payslips/<uuid:pk>", views.payslip, name="payroll-payslip"),
    path("payroll/recalls", views.recalls, name="payroll-recalls"),
    path("payroll/declarations/<uuid:pk>", views.declaration, name="payroll-declaration"),
    path("payroll/employees/<uuid:pk>", views.employee_file, name="payroll-employee"),
    path("payroll/config", views.config, name="payroll-config"),
    path("payroll/config/defaults", views.install_defaults, name="payroll-defaults"),
    path("payroll/config/registration", views.registration, name="payroll-registration"),
    path("payroll/config/confirm", views.confirm_value, name="payroll-confirm"),
    path("payroll/items", views.items, name="payroll-items"),
    path("payroll/items/<uuid:pk>", views.item_detail, name="payroll-item"),
    path("payroll/items/<uuid:pk>/versions", views.item_version, name="payroll-item-version"),
    path("payroll/constants/<uuid:pk>/values", views.constant_value, name="payroll-constant-value"),
]
