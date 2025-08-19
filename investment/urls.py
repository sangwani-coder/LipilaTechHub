from django.urls import path
from . import views

urlpatterns = [
    # Console
    path('', views.index, name='index'),
    path('console/', views.InvestmentConsoleView.as_view(), name='dashboard'),
    # Investor URLs
    path('investor/register/', views.register_investor, name='register_investor'),
    path('investor/dashboard/', views.InvestorDashboardView.as_view(), name='investor_dashboard'),
    path('investors/', views.InvestorListView.as_view(), name='investors_list'),
    path('investors/<int:pk>/', views.InvestorDetailView.as_view(), name='investor_detail'),
    path('investors/<int:pk>/edit/', views.InvestorUpdateView.as_view(), name='investor_edit'),
    
    # Beer Stock URLs
    path('inventory/stocks/', views.StockItemListView.as_view(), name='stock_list'),
    path('inventory/stocks/add/', views.StockItemCreateView.as_view(), name='stock_add'),
    path('inventory/stocks/<int:pk>/edit/', views.StockItemUpdateView.as_view(), name='stock_edit'),
    path('investments/<int:pk>/close/', views.InvestmentCloseView.as_view(), name='investment_close'),
    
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