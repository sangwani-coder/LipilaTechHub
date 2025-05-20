from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from commanddesk.decorators import custom_login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from .models import (Investor, Investment, StockItem, Payout,
                     StockMovement)
from .forms import (
    InvestorRegistrationForm, StockItemForm, InvestmentForm,
    StockMovementForm, ProfitCalculationForm, InvestorUpdateForm
)
from lipila.forms import UserRegistrationForm
from lipila.utils import get_user_business


@custom_login_required
def investment_console(request):
    """renders investments management console"""
    return render(request, 'investment_console.html')

# Investor Views
@custom_login_required
def register_investor(request):
    user_form = UserRegistrationForm(request.POST or None)
    investor_form = InvestorRegistrationForm(request.POST or None)
    
    if request.method == 'POST':
        if user_form.is_valid() and investor_form.is_valid():
            try:
                # Save user first
                user = user_form.save(commit=False)
                user.set_password(user_form.cleaned_data['password'])
                user.save()
                
                # Then save investor with user reference
                investor = investor_form.save(commit=False)
                investor.user = user
                investor.business = get_user_business(request.user)
                investor.save()
                
                messages.success(request, 'Investor account created successfully.')
                return redirect('investment:investors_list')
            
            except Exception as e:
                messages.error(request, f'Error creating investor: {str(e)}')
    
    context = {
        'user_form': user_form,
        'investor_form': investor_form,
    }
    return render(request, 'investors/register.html', context)

class InvestorListView(LoginRequiredMixin, ListView):
    model = Investor
    template_name = 'investors/investors_list.html'
    context_object_name = 'investors'
    paginate_by = 20
    
    def get_queryset(self):
        """
        Restrict to investors in the same business
        """
        return Investor.objects.filter(business=get_user_business(self.request.user))


class InvestorDetailView(LoginRequiredMixin, DetailView):
    model = Investor
    template_name = 'investors/investor_detail.html'
    context_object_name = 'investor'

    def get_queryset(self):
        # Restrict to investors in the same business
        return Investor.objects.filter(business=get_user_business(self.request.user))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        investor = self.get_object()
        context['investments'] = investor.investments.select_related('stock')
        context['payouts'] = Payout.objects.filter(
            investment__investor=investor
        ).order_by('-period_end')[:10]
        return context


class InvestorUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Investor
    form_class = InvestorUpdateForm
    template_name = 'investors/investor_edit.html'
    success_url = reverse_lazy('investment_investors_list')
    success_message = "Investor updated successfully"

    def get_queryset(self):
        # Restrict to investors in the same business
        return Investor.objects.filter(business=get_user_business(self.request.user))

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    

class InvestorDashboardView(LoginRequiredMixin, DetailView):
    model = Investor
    template_name = 'investors/dashboard.html'
    
    def get_object(self):
        return get_object_or_404(Investor, user=self.request.user)

# Beer Stock Views
class StockItemListView(LoginRequiredMixin, ListView):
    model = StockItem
    template_name = 'inventory/stock_list.html'
    context_object_name = 'stock'

class StockItemCreateView(LoginRequiredMixin, CreateView):
    model = StockItem
    form_class = StockItemForm
    template_name = 'inventory/stock_form.html'
    success_url = reverse_lazy('investment:stock_list')

class StockItemUpdateView(LoginRequiredMixin, UpdateView):
    model = StockItem
    form_class = StockItemForm
    template_name = 'inventory/stock_form.html'
    success_url = reverse_lazy('investment:stock_list')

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
        form.instance.purchase_price = form.instance.stock.cost_price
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

@custom_login_required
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
    success_url = reverse_lazy('investment:stock_movement_list')
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

# Admin Reports
@custom_login_required
def investment_report(request):
    investments = Investment.objects.filter(is_active=True).select_related('investor', 'stock')
    total_invested = sum(inv.total_investment for inv in investments)
    total_payouts = sum(p.amount for p in Payout.objects.all())
    
    context = {
        'investments': investments,
        'total_invested': total_invested,
        'total_payouts': total_payouts,
    }
    return render(request, 'reports/investment_report.html', context)