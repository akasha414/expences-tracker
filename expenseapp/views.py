
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.db.models import Sum
from django.http import HttpResponse
from django.utils import timezone
import datetime

from .models import Budget, Expense


# ─────────────────────────────────────────────────────────
# HELPER: Send email safely
# ─────────────────────────────────────────────────────────
def send_email_safe(subject, body, recipient_email):
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email='mshan554252@gmail.com',
            recipient_list=[recipient_email],
            fail_silently=False,
        )
    except Exception as e:
        print(f"Email error: {e}")


# ─────────────────────────────────────────────────────────
# REGISTER VIEW
# ─────────────────────────────────────────────────────────
def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if not username or not email or not password:
            messages.error(request, 'All fields are required.')
            return render(request, 'register.html')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'register.html')

        user = User.objects.create_user(username=username, email=email, password=password)
        user.save()

        # Send welcome email
        send_email_safe(
            subject="Welcome to Expense Manager",
            body=f"Hello {username},\n\nYour account has been created successfully!\n\nStart managing your expenses smartly.\n\nBest regards,\nExpense Manager Team",
            recipient_email=email,
        )

        messages.success(request, 'Account created successfully! Please login.')
        return redirect('login')

    return render(request, 'register.html')


# ─────────────────────────────────────────────────────────
# LOGIN VIEW
# ─────────────────────────────────────────────────────────
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)

            now_str = timezone.now().strftime('%Y-%m-%d %H:%M:%S UTC')
            send_email_safe(
                subject="Login Successful - Expense Manager",
                body=f"Hello {user.username},\n\nYou logged in successfully at {now_str}.\n\nIf this wasn't you, please change your password immediately.\n\nBest regards,\nExpense Manager Team",
                recipient_email=user.email,
            )

            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


# ─────────────────────────────────────────────────────────
# LOGOUT VIEW
# ─────────────────────────────────────────────────────────
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


# ─────────────────────────────────────────────────────────
# DASHBOARD VIEW
# ─────────────────────────────────────────────────────────
@login_required
def dashboard_view(request):
    user = request.user
    budgets = Budget.objects.filter(user=user)
    expenses = Expense.objects.filter(user=user)

    total_budget = budgets.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_expenses = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    remaining_balance = total_budget - total_expenses

    spending_percentage = 0
    if total_budget > 0:
        spending_percentage = min((total_expenses / total_budget) * 100, 100)

    recent_expenses = expenses.order_by('-date', '-created_at')[:5]

    exceeded_budgets = [b for b in budgets if b.is_exceeded()]

    context = {
        'total_budget': total_budget,
        'total_expenses': total_expenses,
        'remaining_balance': remaining_balance,
        'spending_percentage': round(spending_percentage, 1),
        'recent_expenses': recent_expenses,
        'exceeded_budgets': exceeded_budgets,
        'active_page': 'dashboard',
    }
    return render(request, 'dashboard.html', context)


# ─────────────────────────────────────────────────────────
# BUDGET VIEW
# ─────────────────────────────────────────────────────────
@login_required
def budget_view(request):
    user = request.user

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        total_amount = request.POST.get('total_amount', '').strip()
        month = request.POST.get('month', '').strip()

        if not title or not total_amount or not month:
            messages.error(request, 'All fields are required.')
        else:
            try:
                total_amount = float(total_amount)
                if total_amount <= 0:
                    messages.error(request, 'Amount must be greater than 0.')
                else:
                    Budget.objects.create(
                        user=user,
                        title=title,
                        total_amount=total_amount,
                        month=month,
                    )
                    messages.success(request, f'Budget "{title}" created successfully!')
            except ValueError:
                messages.error(request, 'Invalid amount entered.')
        return redirect('budget')

    budgets = Budget.objects.filter(user=user)

    budget_data = []
    for b in budgets:
        spent = float(b.get_spent_amount())
        total = float(b.total_amount)
        remaining = total - spent
        pct = (spent / total * 100) if total > 0 else 0
        budget_data.append({
            'obj': b,
            'spent': spent,
            'remaining': remaining,
            'percentage': round(pct, 1),
            'exceeded': spent > total,
        })

    context = {
        'budget_data': budget_data,
        'month_choices': Budget.MONTH_CHOICES,
        'active_page': 'budget',
    }
    return render(request, 'budget.html', context)


# ─────────────────────────────────────────────────────────
# EXPENSE VIEW
# ─────────────────────────────────────────────────────────
@login_required
def expense_view(request):
    user = request.user
    budgets = Budget.objects.filter(user=user)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        amount = request.POST.get('amount', '').strip()
        category = request.POST.get('category', '').strip()
        budget_id = request.POST.get('budget', '').strip()
        date = request.POST.get('date', '').strip()
        description = request.POST.get('description', '').strip()

        if not title or not amount or not category or not budget_id or not date:
            messages.error(request, 'All required fields must be filled.')
        else:
            try:
                amount_val = float(amount)
                budget_obj = Budget.objects.get(id=budget_id, user=user)

                if amount_val > float(budget_obj.get_remaining_amount()):
                    messages.error(request, f'❌ Budget "{budget_obj.title}" is full or insufficient! Please increase this budget or create a new one.')
                else:
                    expense = Expense.objects.create(
                        user=user,
                        budget=budget_obj,
                        title=title,
                        amount=amount_val,
                        category=category,
                        date=date,
                        description=description,
                    )
                    messages.success(request, f'Expense "{title}" added successfully!')

            except Budget.DoesNotExist:
                messages.error(request, 'Selected budget does not exist.')
            except ValueError:
                messages.error(request, 'Invalid amount entered.')

        return redirect('expense')

    expenses = Expense.objects.filter(user=user).select_related('budget')
    expense_total = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

    context = {
        'expenses': expenses,
        'budgets': budgets,
        'category_choices': Expense.CATEGORY_CHOICES,
        'active_page': 'expense',
        'today': datetime.date.today().isoformat(),
        'expense_total': expense_total,
    }
    return render(request, 'expense.html', context)


# ─────────────────────────────────────────────────────────
# DELETE EXPENSE VIEW
# ─────────────────────────────────────────────────────────
@login_required
def delete_expense(request, expense_id):
    try:
        expense = Expense.objects.get(id=expense_id, user=request.user)
        title = expense.title
        expense.delete()
        messages.success(request, f'Expense "{title}" removed successfully.')
    except Expense.DoesNotExist:
        messages.error(request, 'Expense not found.')
    return redirect(request.META.get('HTTP_REFERER', 'expense'))



# ─────────────────────────────────────────────────────────
# REPORT DOWNLOAD VIEW  (PDF via xhtml2pdf)
# ─────────────────────────────────────────────────────────
@login_required
def download_report(request):
    from io import BytesIO
    from xhtml2pdf import pisa
    from django.template.loader import get_template

    user = request.user
    budgets = Budget.objects.filter(user=user)
    expenses = Expense.objects.filter(user=user).select_related('budget')

    total_budget  = budgets.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_expenses = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    remaining     = float(total_budget) - float(total_expenses)
    spending_pct  = round((float(total_expenses) / float(total_budget) * 100), 1) if total_budget else 0

    # Build rich budget data for the template
    budget_data = []
    for b in budgets:
        spent   = float(b.get_spent_amount())
        total   = float(b.total_amount)
        rem     = total - spent
        pct     = round((spent / total * 100), 1) if total > 0 else 0
        budget_data.append({
            'obj': b,
            'spent': spent,
            'remaining': rem,
            'percentage': pct,
            'exceeded': spent > total,
        })

    context = {
        'user': user,
        'generated_at': timezone.now().strftime('%d %B %Y, %H:%M UTC'),
        'total_budget': float(total_budget),
        'total_expenses': float(total_expenses),
        'remaining': remaining,
        'spending_pct': spending_pct,
        'budget_data': budget_data,
        'expenses': expenses,
    }

    template = get_template('report_pdf.html')
    html_string = template.render(context)

    buffer = BytesIO()
    pisa_status = pisa.CreatePDF(html_string, dest=buffer)

    if pisa_status.err:
        return HttpResponse('Error generating PDF', status=500)

    buffer.seek(0)
    filename = f"expense_report_{user.username}_{datetime.date.today()}.pdf"
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
