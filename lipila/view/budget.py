from commanddesk.decorators import custom_login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.generic import ListView, CreateView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin

# Custom modules
from lipila.models import Budget, Expense
from lipila.forms import ExpenseForm

# ListView for displaying all expenses
class ExpenseListView(LoginRequiredMixin, ListView):
    model = Expense
    template_name = 'lipila/regular/expense_tracker.html'  # Path to your template
    context_object_name = 'expenses'  # Name for accessing in the template

    def get_queryset(self):
        # Display only the logged-in user's expenses
        return Expense.objects.filter(user=self.request.user)

# CreateView for adding a new expense
class ExpenseCreateView(LoginRequiredMixin, CreateView):
    model = Expense
    form_class = ExpenseForm
    template_name = 'lipila/regular/expense_add.html'  # Path to your template
    success_url = reverse_lazy('lipila:add_expense')  # Redirect after successful addition

    def form_valid(self, form):
        # Automatically associate the expense with the logged-in user
        form.instance.user = self.request.user
        return super().form_valid(form)

    # return a redirect to expense_tracker
    def get_success_url(self):
        return reverse_lazy('lipila:expense_tracker', kwargs={'user': self.request.user})

@custom_login_required
def expense_tracker(request, user):
	expenses = Expense.objects.filter(user=request.user)
	budget = Budget.objects.get(user=request.user)
	context = {
		'total_budget': budget.total_budget,
		'month': budget.month,
		'expenses': expenses,
		}
	return render(request, 'lipila/regular/expense_tracker.html', context)


def budget_maker(request, user):
    if request.method == "POST":
        # Retrieve data from the form
        month = request.POST.get("month")
        total_budget = request.POST.get("total_budget")

        if not month or not total_budget:
            messages.error(request, "All fields are required.")
            return redirect("lipila:budget_maker", request.user)

        # Save the budget to the database
        Budget.objects.create(user=request.user, month=month, total_budget=total_budget)
        messages.success(request, "Budget saved successfully!")
        return redirect("lipila:budget_maker", request.user)

    # Fetch existing budgets for the logged-in user
    budgets = Budget.objects.filter(user=request.user).order_by("-month")
    return render(request, "lipila/regular/budget_maker.html", {"budgets": budgets})
