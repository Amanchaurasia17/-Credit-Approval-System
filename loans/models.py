from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class Customer(models.Model):
    """
    Customer model to store customer information
    """
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    age = models.IntegerField(validators=[MinValueValidator(18)])
    phone_number = models.BigIntegerField()
    monthly_salary = models.IntegerField(validators=[MinValueValidator(0)])
    approved_limit = models.IntegerField(validators=[MinValueValidator(0)])
    current_debt = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    class Meta:
        db_table = 'customers'
        indexes = [
            models.Index(fields=['customer_id']),
            models.Index(fields=['phone_number']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} (ID: {self.customer_id})"
    
    @property
    def name(self):
        return f"{self.first_name} {self.last_name}"


class Loan(models.Model):
    """
    Loan model to store loan information
    """
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(
        Customer, 
        on_delete=models.CASCADE, 
        related_name='loans',
        db_column='customer_id'
    )
    loan_amount = models.DecimalField(
        max_digits=12, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    tenure = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Tenure in months"
    )
    interest_rate = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    monthly_repayment = models.DecimalField(
        max_digits=12, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="EMI amount"
    )
    emis_paid_on_time = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)]
    )
    start_date = models.DateField()
    end_date = models.DateField()
    
    class Meta:
        db_table = 'loans'
        indexes = [
            models.Index(fields=['customer', 'start_date']),
            models.Index(fields=['loan_id']),
        ]
    
    def __str__(self):
        return f"Loan {self.loan_id} - Customer {self.customer.customer_id}"
    
    @property
    def is_active(self):
        """Check if loan is currently active"""
        from datetime import date
        return self.end_date >= date.today()
    
    @property
    def repayments_left(self):
        """Calculate number of EMIs left"""
        from datetime import date
        from dateutil.relativedelta import relativedelta
        
        today = date.today()
        if today >= self.end_date:
            return 0
        
        # Calculate months between today and end_date
        delta = relativedelta(self.end_date, today)
        months_left = delta.years * 12 + delta.months + (1 if delta.days > 0 else 0)
        
        return max(0, months_left)
