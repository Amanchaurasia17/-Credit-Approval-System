from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta
from django.db.models import Sum, Count, Q
from .models import Customer, Loan


class CreditScoreCalculator:
    """
    Calculate credit score based on historical loan data
    """
    
    @staticmethod
    def calculate_credit_score(customer_id):
        """
        Calculate credit score for a customer (0-100)
        
        Components:
        i. Past Loans paid on time
        ii. No of loans taken in past
        iii. Loan activity in current year
        iv. Loan approved volume
        v. If sum of current loans > approved limit, credit score = 0
        """
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return 0
        
        loans = Loan.objects.filter(customer=customer)
        
        if not loans.exists():
            return 100  # New customer with no history gets perfect score
        
        # Component v: Check if current debt exceeds approved limit
        active_loans = loans.filter(end_date__gte=date.today())
        current_debt = active_loans.aggregate(total=Sum('loan_amount'))['total'] or Decimal('0')
        
        if current_debt > customer.approved_limit:
            return 0
        
        # Initialize score
        score = 0
        
        # Component i: Past Loans paid on time (40 points max)
        total_loans = loans.count()
        total_emis = sum(loan.tenure for loan in loans)
        total_paid_on_time = sum(loan.emis_paid_on_time for loan in loans)
        
        if total_emis > 0:
            on_time_ratio = total_paid_on_time / total_emis
            score += on_time_ratio * 40
        
        # Component ii: Number of loans taken in past (20 points max)
        # Fewer loans is better
        if total_loans <= 3:
            score += 20
        elif total_loans <= 6:
            score += 15
        elif total_loans <= 10:
            score += 10
        else:
            score += 5
        
        # Component iii: Loan activity in current year (20 points max)
        current_year = date.today().year
        current_year_loans = loans.filter(start_date__year=current_year).count()
        
        if current_year_loans == 0:
            score += 20  # No new loans this year is good
        elif current_year_loans <= 2:
            score += 15
        elif current_year_loans <= 4:
            score += 10
        else:
            score += 5
        
        # Component iv: Loan approved volume (20 points max)
        total_approved_volume = loans.aggregate(total=Sum('loan_amount'))['total'] or Decimal('0')
        
        if customer.approved_limit > 0:
            volume_ratio = float(total_approved_volume) / float(customer.approved_limit)
            if volume_ratio <= 1:
                score += 20
            elif volume_ratio <= 2:
                score += 15
            elif volume_ratio <= 3:
                score += 10
            else:
                score += 5
        
        return min(100, max(0, int(score)))
    
    @staticmethod
    def get_interest_rate_for_score(credit_score):
        """
        Get appropriate interest rate based on credit score
        
        - If credit_rating > 50, approve loan
        - If 50 > credit_rating > 30, approve loans with interest rate > 12%
        - If 30 > credit_rating > 10, approve loans with interest rate > 16%
        - If 10 > credit_rating, don't approve any loans
        """
        if credit_score > 50:
            return Decimal('10.0')  # Base rate for good credit
        elif credit_score > 30:
            return Decimal('12.0')
        elif credit_score > 10:
            return Decimal('16.0')
        else:
            return None  # Don't approve
    
    @staticmethod
    def calculate_monthly_installment(loan_amount, interest_rate, tenure):
        """
        Calculate monthly installment using compound interest
        
        Formula: EMI = [P x R x (1+R)^N]/[(1+R)^N-1]
        where:
        P = Principal loan amount
        R = Monthly interest rate (annual rate / 12 / 100)
        N = Number of monthly installments
        """
        P = float(loan_amount)
        annual_rate = float(interest_rate)
        R = annual_rate / 12 / 100
        N = tenure
        
        if R == 0:
            return Decimal(str(P / N))
        
        emi = (P * R * pow(1 + R, N)) / (pow(1 + R, N) - 1)
        return Decimal(str(round(emi, 2)))
    
    @staticmethod
    def check_emi_to_salary_ratio(customer, new_emi):
        """
        Check if sum of all current EMIs + new EMI > 50% of monthly salary
        """
        active_loans = Loan.objects.filter(
            customer=customer,
            end_date__gte=date.today()
        )
        
        current_emis = active_loans.aggregate(total=Sum('monthly_repayment'))['total'] or Decimal('0')
        total_emis = current_emis + new_emi
        
        max_allowed = Decimal(str(customer.monthly_salary * 0.5))
        
        return total_emis <= max_allowed
