from django.urls import path
from . import views

urlpatterns = [
    # Console
    path('console/', views.investment_console, name='investment_dashboard'),
    # Investor URLs
    path('investor/register/', views.register_investor, name='register_investor'),
    path('investor/dashboard/', views.InvestorDashboardView.as_view(), name='investor_dashboard'),
    
    # Beer Crate URLs
    path('inventory/crates/', views.StockItemListView.as_view(), name='crate_list'),
    path('inventory/crates/add/', views.StockItemCreateView.as_view(), name='crate_add'),
    path('inventory/crates/<int:pk>/edit/', views.StockItemUpdateView.as_view(), name='crate_edit'),
    
    # Investment URLs
    path('investments/', views.InvestmentListView.as_view(), name='investment_list'),
    path('investments/add/', views.InvestmentCreateView.as_view(), name='investment_add'),
    path('investments/<int:pk>/', views.InvestmentDetailView.as_view(), name='investment_detail'),
    
    # Payout URLs
    path('payouts/', views.PayoutListView.as_view(), name='payout_list'),
    path('payouts/calculate/', views.calculate_payouts, name='calculate_payouts'),
    
    # Stock Management URLs
    path('inventory/movements/', views.StockMovementListView.as_view(), name='stock_movement_list'),
    path('inventory/movements/add/', views.StockMovementCreateView.as_view(), name='stock_movement_add'),
    
    # Reports
    path('reports/investments/', views.investment_report, name='investment_report'),
]