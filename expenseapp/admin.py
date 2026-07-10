
from django.contrib import admin
from .models import Budget, Expense


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'total_amount', 'month', 'created_at')
    list_filter = ('month', 'user')
    search_fields = ('title', 'user__username')
    ordering = ('-created_at',)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'amount', 'category', 'date', 'budget')
    list_filter = ('category', 'date', 'user')
    search_fields = ('title', 'user__username', 'budget__title')
    ordering = ('-date',)
