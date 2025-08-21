from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView, ListView
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.timezone import now
from commanddesk.models import PayrollPeriod, PayrollRecord
from commanddesk.decorators import custom_login_required
from lipila.utils import get_business_profile
from lipila.forms import AddPayrollRecordForm, PayrollPeriodForm, PayrollRecordEditForm


# Payroll Management Views
@custom_login_required
def hr_payslip_view(request):
    """
    Render the payslip page.
    """
    return render(request, 'payroll/payslip.html')


@custom_login_required
def close_payroll_period(request, pk):
    """Closes the payroll period"""
    payroll_period = get_object_or_404(PayrollPeriod, pk=pk)
    payroll_period.close_period(request.user)
    payroll_period.save()
    messages.success(
        request, f"Payroll {payroll_period.get_period_display_name()} Closed.")
    return redirect('hr_hub:payroll_period_detail', pk=pk)


@custom_login_required
def create_payroll_period(request):
    """
    Handles the creation of a new payroll period.
    """
    if request.method == 'POST':
        form = PayrollPeriodForm(request.POST)
        if form.is_valid():
            payroll_record = form.save(commit=False)
            payroll_record.company = get_business_profile(request.user)
            payroll_record.created_by = request.user
            payroll_record.save()
            messages.success(request, f"Payroll # {payroll_record.id} Created")
            return redirect('hr_hub:payroll_period_summary')
    else:
        form = PayrollPeriodForm()

    return render(request, 'payroll/payroll_create.html', {'form': form})


@custom_login_required
def edit_payroll_period(request, pk):
    """Handles the editing of a payroll period.
    """
    payroll = get_object_or_404(PayrollPeriod, pk=pk)
    if request.method == 'POST':
        form = PayrollPeriodForm(request.POST, instance=payroll)
        if form.is_valid():
            payroll = form.save(commit=False)
            payroll.updated_by = request.user
            payroll.updated_on = now()
            payroll.save()
            messages.success(request, f"Payroll #{payroll.pk} Updated")
            return redirect('hr_hub:payroll_period_detail', pk=payroll.pk)
    form = PayrollPeriodForm(instance=payroll)
    return render(request, "payroll/edit_payroll_period.html", {"form": form})


@custom_login_required
def add_payroll_record(request, pk):
    """
    Handles the editing of a payroll record.
    """
    payroll_period = get_object_or_404(PayrollPeriod, pk=pk)
    if request.method == 'POST':
        form = AddPayrollRecordForm(request.POST, request=request, payroll_period=payroll_period)
        if form.is_valid():
            payroll_record = form.save(commit=False)
            payroll_record.payroll_period = payroll_period
            payroll_record.created_by = request.user
            payroll_record.save()
            messages.success(request, f"Payroll # {payroll_record.id} Added")
            return redirect('hr_hub:payroll_period_detail', pk=payroll_record.pk)
        else:
            messages.error(request, "Please correct errors below.")
            form = AddPayrollRecordForm(request=request)
            return render(request, 'payroll/add_payroll_record.html', {'payroll_period': payroll_period, 'form': form})
    form = AddPayrollRecordForm(request=request, payroll_period=payroll_period)
    messages.info(request, "Please fill in the form to add a payroll record.")
    return render(request, 'payroll/add_payroll_record.html', {'payroll_period': payroll_period, 'form': form})

@custom_login_required
def edit_payroll_record(request, pk):
    record = get_object_or_404(PayrollRecord, pk=pk)
    if request.method == 'POST':
        form = PayrollRecordEditForm(request.POST, instance=record, request=request)
        if form.is_valid():
            form.save()
            messages.success(request, f"Payroll Record #{record.id} Updated")
            return redirect('hr_hub:payroll_period_detail', pk=record.payroll_period.pk)
        else:
            messages.error(request, f"Please correct errors. {form.errors}")
            form = PayrollRecordEditForm(instance=record, request=request)
            context = {
                'form': form,
                'payroll_period': record.payroll_period,
                'record': record
            }
            return render(request, 'payroll/edit_payroll_record.html', context)
    form = PayrollRecordEditForm(instance=record, request=request)
    context = {
        'form': form,
        'payroll_period': record.payroll_period,
        'record': record
    }
    messages.info(request, "Please fill in the form to edit the payroll record.")
    
    return render(request, 'payroll/edit_payroll_record.html', context)


class PayrollPeriodSummaryView(LoginRequiredMixin, ListView):
    """Manages the display of all Payrolls for a business as a table."""
    model = PayrollPeriod
    template_name = 'payroll/payroll_period_summary.html'
    context_object_name = 'payroll_periods'

    def get_queryset(self):
        """Only show payroll periods belonging to the user's company."""
        return (
            super()
            .get_queryset()
            .filter(company=get_business_profile(self.request.user))
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payroll_periods = self.object_list
        # Calculate summary statistics
        context.update({
            'total_payrolls': payroll_periods.count(),
        })
        return context


class PayrollPeriodDetailView(LoginRequiredMixin, DetailView):
    """
    Manages the display of a payrolls Details
    """
    model = PayrollPeriod
    template_name = 'payroll/payroll_period_detail.html'
    context_object_name = 'payroll_period'

    def get_queryset(self):
        """Only show payroll periods belonging to the user's company"""
        return super().get_queryset().filter(company=get_business_profile(self.request.user))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payroll_period = self.object
        # Get all payroll records for this period
        payroll_records = payroll_period.get_payroll_records()
        # Calculate summary statistics
        context.update({
            'total_employees': payroll_period.employee_count,
            'total_gross_pay': payroll_period.total_company_payroll(),
            'total_deductions': payroll_period.total_company_deductions(),
            'total_net_pay': payroll_period.total_company_net_pay(),
            'payroll_records': payroll_records,
            'earnings_columns': [
                'Monthly Pay', 'Overtime', 'Bonus', 'Meal Allowance',
                'Total Earnings'
            ],
            'deductions_columns': [
                'Total Deductions'
            ],
            'is_current_period': payroll_period.is_current_period(),
        })
        return context
