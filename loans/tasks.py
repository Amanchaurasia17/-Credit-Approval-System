from celery import shared_task
from django.core.management import call_command
import openpyxl
from datetime import datetime
from decimal import Decimal
from .models import Customer, Loan


@shared_task
def ingest_customer_data(file_path):
    """
    Background task to ingest customer data from Excel file
    """
    try:
        workbook = openpyxl.load_workbook(file_path)
        sheet = workbook.active
        
        customers_created = 0
        
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row[0]:  # Skip empty rows
                continue
            
            customer_id, first_name, last_name, age, phone_number, monthly_salary, approved_limit, current_debt = row
            
            # Create or update customer
            customer, created = Customer.objects.update_or_create(
                customer_id=customer_id,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'age': int(age) if age else 0,
                    'phone_number': int(phone_number) if phone_number else 0,
                    'monthly_salary': int(monthly_salary) if monthly_salary else 0,
                    'approved_limit': int(approved_limit) if approved_limit else 0,
                    'current_debt': Decimal(str(current_debt)) if current_debt else Decimal('0.00')
                }
            )
            
            if created:
                customers_created += 1
        
        return f"Successfully ingested {customers_created} customers"
    
    except Exception as e:
        return f"Error ingesting customer data: {str(e)}"


@shared_task
def ingest_loan_data(file_path):
    """
    Background task to ingest loan data from Excel file
    """
    try:
        workbook = openpyxl.load_workbook(file_path)
        sheet = workbook.active
        
        loans_created = 0
        
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row[0]:  # Skip empty rows
                continue
            
            customer_id, loan_id, loan_amount, tenure, interest_rate, monthly_repayment, emis_paid_on_time, start_date, end_date = row
            
            # Get customer
            try:
                customer = Customer.objects.get(customer_id=customer_id)
            except Customer.DoesNotExist:
                continue
            
            # Parse dates
            if isinstance(start_date, str):
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            if isinstance(end_date, str):
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # Create or update loan
            loan, created = Loan.objects.update_or_create(
                loan_id=loan_id,
                defaults={
                    'customer': customer,
                    'loan_amount': Decimal(str(loan_amount)) if loan_amount else Decimal('0.00'),
                    'tenure': int(tenure) if tenure else 0,
                    'interest_rate': Decimal(str(interest_rate)) if interest_rate else Decimal('0.00'),
                    'monthly_repayment': Decimal(str(monthly_repayment)) if monthly_repayment else Decimal('0.00'),
                    'emis_paid_on_time': int(emis_paid_on_time) if emis_paid_on_time else 0,
                    'start_date': start_date,
                    'end_date': end_date
                }
            )
            
            if created:
                loans_created += 1
        
        return f"Successfully ingested {loans_created} loans"
    
    except Exception as e:
        return f"Error ingesting loan data: {str(e)}"
