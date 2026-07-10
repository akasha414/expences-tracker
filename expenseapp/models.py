
from django.db import models
from django.contrib.auth.models import User


class Budget(models.Model):
    MONTH_CHOICES = [
        ('January', 'January'),
        ('February', 'February'),
        ('March', 'March'),
        ('April', 'April'),
        ('May', 'May'),
        ('June', 'June'),
        ('July', 'July'),
        ('August', 'August'),
        ('September', 'September'),
        ('October', 'October'),
        ('November', 'November'),
        ('December', 'December'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    title = models.CharField(max_length=200)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    month = models.CharField(max_length=20, choices=MONTH_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.month}"

    def get_spent_amount(self):
        total = self.expenses.aggregate(models.Sum('amount'))['amount__sum']
        return total or 0

    def get_remaining_amount(self):
        return self.total_amount - self.get_spent_amount()

    def get_spent_percentage(self):
        if self.total_amount > 0:
            return (self.get_spent_amount() / self.total_amount) * 100
        return 0

    def is_exceeded(self):
        return self.get_spent_amount() > self.total_amount


class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('food', 'Food'),
        ('transport', 'Transport'),
        ('education', 'Education'),
        ('shopping', 'Shopping'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expenses')
    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name='expenses')
    title = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    date = models.DateField()
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.title} - {self.amount}"

    def get_category_icon(self):
        icons = {
            'food': '🍔',
            'transport': '🚗',
            'education': '📚',
            'shopping': '🛍️',
            'other': '📦',
        }
        return icons.get(self.category, '📦')
