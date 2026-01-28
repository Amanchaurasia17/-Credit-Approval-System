from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from datetime import date
from dateutil.relativedelta import relativedelta
from decimal import Decimal

from .models import Customer, Loan
from .serializers import (
    CustomerRegistrationSerializer,
    CustomerResponseSerializer,
    CheckEligibilitySerializer,
    EligibilityResponseSerializer,
    CreateLoanSerializer,
    LoanResponseSerializer,
    LoanDetailSerializer,
    LoanListItemSerializer
)
from .credit_score import CreditScoreCalculator


@api_view(['POST'])
def register_customer(request):
    """
    Register a new customer
    
    POST /register
    """
    serializer = CustomerRegistrationSerializer(data=request.data)
    
    if serializer.is_valid():
        customer = serializer.save()
        response_serializer = CustomerResponseSerializer(customer)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def check_eligibility(request):
    """
    Check loan eligibility for a customer
    
    POST /check-eligibility
    """
    serializer = CheckEligibilitySerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    customer_id = serializer.validated_data['customer_id']
    loan_amount = serializer.validated_data['loan_amount']
    interest_rate = serializer.validated_data['interest_rate']
    tenure = serializer.validated_data['tenure']
    
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Calculate credit score
    credit_score = CreditScoreCalculator.calculate_credit_score(customer_id)
    
    # Determine if loan can be approved based on credit score
    approval = False
    corrected_interest_rate = interest_rate
    
    # Get minimum required interest rate for this credit score
    min_required_rate = CreditScoreCalculator.get_interest_rate_for_score(credit_score)
    
    if min_required_rate is None:
        # Credit score too low (< 10)
        approval = False
    else:
        # Loan can potentially be approved
        approval = True
        
        # Correct interest rate if needed
        if interest_rate < min_required_rate:
            corrected_interest_rate = min_required_rate
    
    # Calculate monthly installment
    monthly_installment = CreditScoreCalculator.calculate_monthly_installment(
        loan_amount, corrected_interest_rate, tenure
    )
    
    # Check EMI to salary ratio (must be < 50%)
    if approval:
        emi_check = CreditScoreCalculator.check_emi_to_salary_ratio(customer, monthly_installment)
        if not emi_check:
            approval = False
    
    response_data = {
        'customer_id': customer_id,
        'approval': approval,
        'interest_rate': interest_rate,
        'corrected_interest_rate': corrected_interest_rate,
        'tenure': tenure,
        'monthly_installment': monthly_installment
    }
    
    response_serializer = EligibilityResponseSerializer(data=response_data)
    response_serializer.is_valid(raise_exception=True)
    
    return Response(response_serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
def create_loan(request):
    """
    Create a new loan based on eligibility
    
    POST /create-loan
    """
    serializer = CreateLoanSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    customer_id = serializer.validated_data['customer_id']
    loan_amount = serializer.validated_data['loan_amount']
    interest_rate = serializer.validated_data['interest_rate']
    tenure = serializer.validated_data['tenure']
    
    try:
        customer = Customer.objects.get(customer_id=customer_id)
    except Customer.DoesNotExist:
        return Response(
            {'error': 'Customer not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Calculate credit score
    credit_score = CreditScoreCalculator.calculate_credit_score(customer_id)
    
    # Check eligibility
    approval = False
    corrected_interest_rate = interest_rate
    message = ""
    
    min_required_rate = CreditScoreCalculator.get_interest_rate_for_score(credit_score)
    
    if min_required_rate is None:
        approval = False
        message = "Loan not approved due to low credit score"
    else:
        approval = True
        
        # Correct interest rate if needed
        if interest_rate < min_required_rate:
            corrected_interest_rate = min_required_rate
    
    # Calculate monthly installment
    monthly_installment = CreditScoreCalculator.calculate_monthly_installment(
        loan_amount, corrected_interest_rate, tenure
    )
    
    # Check EMI to salary ratio
    if approval:
        emi_check = CreditScoreCalculator.check_emi_to_salary_ratio(customer, monthly_installment)
        if not emi_check:
            approval = False
            message = "Loan not approved: Sum of all EMIs exceeds 50% of monthly salary"
    
    loan_id = None
    
    if approval:
        # Create the loan
        start_date = date.today()
        end_date = start_date + relativedelta(months=tenure)
        
        loan = Loan.objects.create(
            customer=customer,
            loan_amount=loan_amount,
            tenure=tenure,
            interest_rate=corrected_interest_rate,
            monthly_repayment=monthly_installment,
            emis_paid_on_time=0,
            start_date=start_date,
            end_date=end_date
        )
        
        loan_id = loan.loan_id
        message = "Loan approved successfully"
        
        # Update customer's current debt
        customer.current_debt += loan_amount
        customer.save()
    
    response_data = {
        'loan_id': loan_id,
        'customer_id': customer_id,
        'loan_approved': approval,
        'message': message,
        'monthly_installment': monthly_installment
    }
    
    response_serializer = LoanResponseSerializer(data=response_data)
    response_serializer.is_valid(raise_exception=True)
    
    return Response(response_serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def view_loan(request, loan_id):
    """
    View loan details and customer details
    
    GET /view-loan/<loan_id>
    """
    loan = get_object_or_404(Loan, loan_id=loan_id)
    
    serializer = LoanDetailSerializer(loan)
    
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
def view_loans_by_customer(request, customer_id):
    """
    View all current loans for a customer
    
    GET /view-loans/<customer_id>
    """
    customer = get_object_or_404(Customer, customer_id=customer_id)
    
    # Get all active loans (where end_date >= today)
    active_loans = Loan.objects.filter(
        customer=customer,
        end_date__gte=date.today()
    ).order_by('-start_date')
    
    loans_data = []
    for loan in active_loans:
        loan_data = {
            'loan_id': loan.loan_id,
            'loan_amount': loan.loan_amount,
            'interest_rate': loan.interest_rate,
            'monthly_installment': loan.monthly_repayment,
            'repayments_left': loan.repayments_left
        }
        loans_data.append(loan_data)
    
    return Response(loans_data, status=status.HTTP_200_OK)
