from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from commanddesk.decorators import custom_login_required
from django.db.models import Q, Sum
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.utils import timezone
from django.http import HttpResponseForbidden
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from .models import (Investor, Investment, StockItem, Payout,
                     StockMovement)
from .forms import (
    InvestorRegistrationForm, StockItemForm, InvestmentForm,
    StockMovementForm, ProfitCalculationForm, InvestorUpdateForm,
    ChangeUserForm
)
from accounts_manager.forms import UserRegistrationForm
from lipila.utils import get_business_profile
from django.contrib.auth import get_user_model
User = get_user_model()

def index(request):
    context = {
        "show_feature":True,"year":2025
    }
    return render(request, 'investment/index.html', context)


class InvestmentConsoleView(LoginRequiredMixin, DetailView):
    model = Investor
    template_name = 'investment/console.html'
    context_object_name = 'investor'
    
    def get_object(self):
        return get_business_profile(self.request.user)
    
    def get_context_data(self, **kwargs):
        context =  super().get_context_data(**kwargs)
        context['payouts'] = Payout.objects.filter(
            investment__investor__business=self.object
        ).order_by('-period_end')[:10]

        context['investor'] = Investor.objects.filter(
            business=self.object
        ).first()
        return context

    def get(self, *args, **kwargs):
        try:
            if self.request.user.investor_profile:
                return redirect('investment:investor_dashboard')
        except Exception:
            return render(self.request, 'investment/console.html')
        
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
                investor.business = get_business_profile(request.user)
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

class InvestorDashboardView(LoginRequiredMixin, DetailView):
    model = Investor
    template_name = 'investors/dashboard.html'
    
    def get_object(self):
        return get_object_or_404(Investor, user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        investor = self.get_object()        
        # Get the last 10 payouts
        context['payouts'] = Payout.objects.filter(
            investment__investor=investor
        ).order_by('-period_end')[:10]
        
        return context
    
    
class InvestorListView(LoginRequiredMixin, ListView):
    model = Investor
    template_name = 'investors/investors_list.html'
    context_object_name = 'investors'
    paginate_by = 20
    
    def get_queryset(self):
        """
        Restrict to investors in the same business and exclude the current logged-in user.
        """
        queryset = Investor.objects.none()
        if hasattr(self.request.user, 'investor_profile'):
            queryset = Investor.objects.filter(business=self.request.user.investor_profile.business)
        elif hasattr(self.request.user, 'businesse_entities'):
            queryset = Investor.objects.filter(business=get_business_profile(self.request.user))
        
        # Exclude the current logged-in user's investor profile
        return queryset.exclude(user=self.request.user)


class InvestorDetailView(LoginRequiredMixin, DetailView):
    model = Investor
    template_name = 'investors/investor_detail.html'
    context_object_name = 'investor'

    def get_queryset(self):
        # Restrict to investors in the same business
        try:
            return Investor.objects.filter(business=self.request.user.investor_profile.business)
        except User.investor_profile.RelatedObjectDoesNotExist:
            return Investor.objects.filter(business=get_business_profile(self.request.user))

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
    success_url = reverse_lazy('investment:investors_list')
    success_message = "Investor updated successfully"

    def get_queryset(self):
        # Restrict to investors in the same business
        return Investor.objects.filter(business=get_business_profile(self.request.user))

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        investor = self.get_object()

        # Add the ChangeUserForm to the context
        if self.request.POST:
            context['user_form'] = ChangeUserForm(self.request.POST, instance=investor.user)
        else:
            context['user_form'] = ChangeUserForm(instance=investor.user)
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        investor_form = self.get_form()
        user_form = ChangeUserForm(self.request.POST, instance=self.object.user)

        if investor_form.is_valid() and user_form.is_valid():
            # Save both forms
            investor_form.save()
            user_form.save()
            messages.success(self.request, self.success_message)
            return redirect(self.success_url)
        else:
            return self.form_invalid(investor_form)
    

# Stock Views
class StockItemListView(LoginRequiredMixin, ListView):
    model = StockItem
    template_name = 'inventory/stock_list.html'
    paginate_by = 20
    context_object_name = 'stocks'

    def get_queryset(self):
        queryset = super().get_queryset()
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(supplier__icontains=search_query)
            )
        return queryset.order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        queryset = self.get_queryset()
        
        context['total_stocks'] = queryset.count()
        context['total_quantity'] = queryset.aggregate(
            total=Sum('quantity_in_stock')
        )['total'] or 0
        context['active_investments'] = Investment.objects.filter(
            stock__in=queryset, is_active=True
        ).count()
        
        return context


class StockItemCreateView(LoginRequiredMixin, CreateView):
    model = StockItem
    form_class = StockItemForm
    template_name = 'inventory/stock_form.html'
    success_url = reverse_lazy('investment:stock_list')
    # add success message
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)
    def get_success_url(self):
        messages.success(self.request, 'Stock item created successfully.')
        return super().get_success_url()
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Add New Stock Item'
        return context


class StockItemUpdateView(LoginRequiredMixin, UpdateView):
    model = StockItem
    form_class = StockItemForm
    template_name = 'inventory/stock_form.html'
    success_url = reverse_lazy('investment:stock_list')

    # add message
    def form_valid(self, form):
        messages.success(self.request, 'Stock item updated successfully.')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Update Stock Item'
        return context


# Investment Views
class InvestmentListView(LoginRequiredMixin, ListView):
    model = Investment
    template_name = 'investments/investments_list.html'
    paginate_by = 10
    context_object_name = 'investments'
    
    def get_queryset(self):
        queryset = super().get_queryset()
        if hasattr(self.request.user, 'investor_profile'):
            # Apply all filtering at the queryset level before pagination
            return queryset.filter(investor=self.request.user.investor_profile).select_related('stock')
        elif hasattr(self.request.user, 'businesse_entities'):
            return queryset.filter(investor__business=get_business_profile(self.request.user)).select_related('stock')
        return queryset.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get the base queryset before pagination occurs
        base_queryset = self.get_queryset()
        
        # Calculate summary values using the full queryset
        context['active_investments'] = base_queryset.filter(is_active=True)
        context['total_invested'] = sum(
            inv.total_investment for inv in base_queryset
        )
        context['total_value'] = sum(
            inv.calculate_current_value() for inv in base_queryset
        )
        context['total_profit'] = context['total_value'] - context['total_invested']
        context['investor'] = self.request.user.investor_profile if hasattr(self.request.user, 'investor_profile') else None
        
        return context


class InvestmentCreateView(LoginRequiredMixin, CreateView):
    model = Investment
    form_class = InvestmentForm
    template_name = 'investments/investment_form.html'
    success_url = reverse_lazy('investment:investment_list')
    
    def form_valid(self, form):
        investor = get_object_or_404(Investor, user=self.request.user)
        form.instance.investor = investor
        form.instance.purchase_price = form.instance.stock.cost_price
        
        response = super().form_valid(form)
        
        # Send success message with payout info
        first_payout = self.object.payouts.first()
        messages.success(
            self.request,
            f"Investment created! First payout of K{first_payout.amount} "
            f"scheduled for {first_payout.period_end.strftime('%b %d, %Y')}"
        )
        
        return response


class InvestmentDetailView(LoginRequiredMixin, DetailView):
    model = Investment
    template_name = 'investments/investment_detail.html'
    
    def get_queryset(self):
        if hasattr(self.request.user, 'investor_profile'):
            return Investment.objects.filter(investor=self.request.user.investor_profile)
        elif hasattr(self.request.user, 'businesse_entities'):
            return Investment.objects.filter(investor__business=get_business_profile(self.request.user))
        return Investment.objects.none()
        


class InvestmentCloseView(LoginRequiredMixin, DeleteView):
    model = Investment
    template_name = 'investments/investment_confirm_close.html'
    success_url = reverse_lazy('investment:investment_list')
    
    def get_object(self, queryset=None):
        investment = get_object_or_404(Investment, pk=self.kwargs['pk'])
        # Verify the investment belongs to the current user
        if not hasattr(self.request.user, 'investor') or investment.investor != self.request.user.investor:
            raise HttpResponseForbidden("You don't have permission to close this investment")
        return investment
    
    def form_valid(self, request, *args, **kwargs):
        investment = self.get_object()
        
        # Calculate final payout if needed
        final_payout = investment.calculate_remaining_value()
        
        # Create final payout record if there's remaining value
        if final_payout > 0:
            Payout.objects.create(
                investment=investment,
                amount=final_payout,
                period_start=investment.last_payout_date or investment.purchase_date,
                period_end=timezone.now().date(),
                payment_method=investment.investor.preferred_payment_method,
                notes=f"Final payout for closed investment #{investment.id}"
            )
        
        # Mark investment as inactive
        investment.is_active = False
        investment.closed_date = timezone.now()
        investment.save()
        
        messages.success(self.request, f"Investment in {investment.stock.name} has been closed successfully")
        return super().form_valid(request, *args, **kwargs)
    
# Payout Views
class PayoutListView(LoginRequiredMixin, ListView):
    model = Payout
    template_name = 'payouts/payout_list.html'
    
    def get_queryset(self):
        if hasattr(self.request.user, 'investor_profile'):
            return Payout.objects.filter(
                investment__investor=self.request.user.investor_profile
            ).select_related('investment__stock')
        elif hasattr(self.request.user, 'businesse_entities'):
            return Payout.objects.filter(
                investment__investor__business=get_business_profile(self.request.user)
            ).select_related('investment__stock')
        return Payout.objects.none()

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