from django.urls import path

from . import views


app_name = "remittances"


urlpatterns = [

    path(
        "transactions/",
        views.RemittanceListCreateView.as_view(),
        name="transaction-list-create",
    ),

    path(
        "transactions/<int:remittance_id>/",
        views.RemittanceDetailView.as_view(),
        name="transaction-detail",
    ),

    path(
        "preview/",
        views.RemittanceCommissionPreviewView.as_view(),
        name="commission-preview",
    ),

    path(
        "transactions/<int:remittance_id>/payout/",
        views.RemittancePayoutView.as_view(),
        name="transaction-payout",
    ),

    path(
        "transactions/<int:remittance_id>/confirm/",
        views.RemittanceConfirmView.as_view(),
        name="transaction-confirm",
    ),

    path(
        "transactions/<int:remittance_id>/cancel/",
        views.RemittanceCancelView.as_view(),
        name="transaction-cancel",
    ),

    path(
        "commission-rules/",
        views.CommissionRuleListCreateView.as_view(),
        name="commission-rule-list-create",
    ),

    path(
        "commission-rules/<int:rule_id>/deactivate/",
        views.CommissionRuleDeactivateView.as_view(),
        name="commission-rule-deactivate",
    ),
]
