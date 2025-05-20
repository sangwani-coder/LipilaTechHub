from django.shortcuts import render
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.urls import reverse_lazy
from .models import (Investor, Investment, StockItem, Payout,
                     StockMovement)
from .forms import (
    InvestorRegistrationForm, StockItemForm, InvestmentForm,
    PayoutForm, StockMovementForm, ProfitCalculationForm
)

def investment_console(request):
    """renders investments management console"""
    return render(request, 'investment/dashboard.html')

# Investor Views
@login_required
def register_investor(request):
    if request.method == 'POST':
        form = InvestorRegistrationForm(request.POST)
        if form.is_valid():
            investor = form.save(commit=False)
            investor.user = request.user
            investor.save()
            return redirect('investor_dashboard')
    else:
        form = InvestorRegistrationForm()
    
    return render(request, 'investors/register.html', {'form': form})

class InvestorDashboardView(LoginRequiredMixin, DetailView):
    model = Investor
    template_name = 'investors/dashboard.html'
    
    def get_object(self):
        return get_object_or_404(Investor, user=self.request.user)

# Beer Crate Views
class StockItemListView(LoginRequiredMixin, ListView):
    model = StockItem
    template_name = 'inventory/crate_list.html'
    context_object_name = 'crates'

class StockItemCreateView(LoginRequiredMixin, CreateView):
    model = StockItem
    form_class = StockItemForm
    template_name = 'inventory/crate_form.html'
    success_url = reverse_lazy('crate_list')

class StockItemUpdateView(LoginRequiredMixin, UpdateView):
    model = StockItem
    form_class = StockItemForm
    template_name = 'inventory/crate_form.html'
    success_url = reverse_lazy('crate_list')

# Investment Views
class InvestmentListView(LoginRequiredMixin, ListView):
    model = Investment
    template_name = 'investments/investment_list.html'
    
    def get_queryset(self):
        investor = get_object_or_404(Investor, user=self.request.user)
        return investor.investments.all()

class InvestmentCreateView(LoginRequiredMixin, CreateView):
    model = Investment
    form_class = InvestmentForm
    template_name = 'investments/investment_form.html'
    
    def form_valid(self, form):
        investor = get_object_or_404(Investor, user=self.request.user)
        form.instance.investor = investor
        form.instance.purchase_price = form.instance.crate.cost_price
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('investment_detail', kwargs={'pk': self.object.pk})

class InvestmentDetailView(LoginRequiredMixin, DetailView):
    model = Investment
    template_name = 'investments/investment_detail.html'
    
    def get_queryset(self):
        investor = get_object_or_404(Investor, user=self.request.user)
        return investor.investments.all()

# Payout Views
class PayoutListView(LoginRequiredMixin, ListView):
    model = Payout
    template_name = 'payouts/payout_list.html'
    
    def get_queryset(self):
        investor = get_object_or_404(Investor, user=self.request.user)
        return Payout.objects.filter(investment__investor=investor).order_by('-period_end')

@login_required
def calculate_payouts(request):
    if request.method == 'POST':
        form = ProfitCalculationForm(request.POST)
        if form.is_valid():
            # This would contain your business logic to calculate payouts
            # based on sales during the period
            period_start = form.cleaned_data['period_start']
            period_end = form.cleaned_data['period_end']
            
            # Pseudocode for payout calculation:
            # 1. Get all active investments
            # 2. For each investment, calculate profit share based on sales
            # 3. Create payout records
            
            return redirect('payout_list')
    else:
        form = ProfitCalculationForm()
    
    return render(request, 'payouts/calculate_payouts.html', {'form': form})

# Stock Management Views
class StockMovementListView(LoginRequiredMixin, ListView):
    model = StockMovement
    template_name = 'inventory/stock_movement_list.html'
    paginate_by = 20

class StockMovementCreateView(LoginRequiredMixin, CreateView):
    model = StockMovement
    form_class = StockMovementForm
    template_name = 'inventory/stock_movement_form.html'
    success_url = reverse_lazy('stock_movement_list')
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

# Admin Reports
@login_required
def investment_report(request):
    if not request.user.is_staff:
        return redirect('home')
    
    investments = Investment.objects.filter(is_active=True).select_related('investor', 'crate')
    total_invested = sum(inv.total_investment for inv in investments)
    total_payouts = sum(p.amount for p in Payout.objects.all())
    
    context = {
        'investments': investments,
        'total_invested': total_invested,
        'total_payouts': total_payouts,
    }
    return render(request, 'reports/investment_report.html', context)