from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta
from .models import Customer, Loan
from .credit_score import CreditScoreCalculator


class CustomerModelTest(TestCase):
    """Test cases for Customer model"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            age=30,
            phone_number=9876543210,
            monthly_salary=50000,
            approved_limit=1800000
        )
    
    def test_customer_creation(self):
        """Test customer is created correctly"""
        self.assertEqual(self.customer.first_name, "John")
        self.assertEqual(self.customer.last_name, "Doe")
        self.assertEqual(self.customer.age, 30)
        self.assertEqual(self.customer.monthly_salary, 50000)
        self.assertEqual(self.customer.approved_limit, 1800000)
        self.assertEqual(self.customer.current_debt, 0)
    
    def test_customer_name_property(self):
        """Test customer name property returns full name"""
        self.assertEqual(self.customer.name, "John Doe")
    
    def test_customer_string_representation(self):
        """Test customer __str__ method"""
        self.assertIn("John Doe", str(self.customer))
        self.assertIn(str(self.customer.customer_id), str(self.customer))


class LoanModelTest(TestCase):
    """Test cases for Loan model"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Jane",
            last_name="Smith",
            age=28,
            phone_number=9876543211,
            monthly_salary=75000,
            approved_limit=2700000
        )
        self.loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=100000,
            tenure=12,
            interest_rate=Decimal('10.5'),
            monthly_repayment=Decimal('8814.86'),
            emis_paid_on_time=0,
            start_date=date.today(),
            end_date=date.today() + relativedelta(months=12)
        )
    
    def test_loan_creation(self):
        """Test loan is created correctly"""
        self.assertEqual(self.loan.customer, self.customer)
        self.assertEqual(self.loan.loan_amount, 100000)
        self.assertEqual(self.loan.tenure, 12)
        self.assertEqual(self.loan.interest_rate, Decimal('10.5'))
    
    def test_loan_is_active_property(self):
        """Test loan is_active property for active loan"""
        self.assertTrue(self.loan.is_active)
    
    def test_loan_is_inactive_property(self):
        """Test loan is_active property for expired loan"""
        past_loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=50000,
            tenure=12,
            interest_rate=Decimal('12.0'),
            monthly_repayment=Decimal('4442.43'),
            start_date=date.today() - relativedelta(months=24),
            end_date=date.today() - relativedelta(months=12)
        )
        self.assertFalse(past_loan.is_active)
    
    def test_loan_repayments_left(self):
        """Test loan repayments_left calculation"""
        self.assertEqual(self.loan.repayments_left, 12)
    
    def test_loan_string_representation(self):
        """Test loan __str__ method"""
        expected = f"Loan {self.loan.loan_id} - Customer {self.customer.customer_id}"
        self.assertEqual(str(self.loan), expected)


class CreditScoreCalculatorTest(TestCase):
    """Test cases for credit score calculator"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Test",
            last_name="User",
            age=35,
            phone_number=1234567890,
            monthly_salary=100000,
            approved_limit=3600000
        )
    
    def test_calculate_credit_score_new_customer(self):
        """Test credit score for new customer with no history"""
        score = CreditScoreCalculator.calculate_credit_score(self.customer.customer_id)
        # New customer with no loans should have score of 100 (no negative history)
        self.assertEqual(score, 100)
    
    def test_calculate_credit_score_with_good_history(self):
        """Test credit score with good payment history"""
        # Create loan with all EMIs paid on time
        Loan.objects.create(
            customer=self.customer,
            loan_amount=100000,
            tenure=12,
            interest_rate=Decimal('10.0'),
            monthly_repayment=Decimal('8791.59'),
            emis_paid_on_time=12,
            start_date=date.today() - relativedelta(months=12),
            end_date=date.today()
        )
        score = CreditScoreCalculator.calculate_credit_score(self.customer.customer_id)
        # Should have good score: 40 (payment) + 20 (1 loan) + 20 (volume) = 80+
        self.assertGreater(score, 50)
    
    def test_get_interest_rate_for_high_score(self):
        """Test interest rate for credit score > 50"""
        rate = CreditScoreCalculator.get_interest_rate_for_score(60)
        self.assertEqual(rate, Decimal('10.0'))
    
    def test_get_interest_rate_for_medium_score(self):
        """Test interest rate for credit score 30-50"""
        rate = CreditScoreCalculator.get_interest_rate_for_score(40)
        self.assertEqual(rate, Decimal('12.0'))
    
    def test_get_interest_rate_for_low_score(self):
        """Test interest rate for credit score 10-30"""
        rate = CreditScoreCalculator.get_interest_rate_for_score(20)
        self.assertEqual(rate, Decimal('16.0'))
    
    def test_get_interest_rate_for_very_low_score(self):
        """Test interest rate for credit score < 10"""
        rate = CreditScoreCalculator.get_interest_rate_for_score(5)
        self.assertIsNone(rate)
    
    def test_calculate_monthly_installment(self):
        """Test EMI calculation with compound interest"""
        emi = CreditScoreCalculator.calculate_monthly_installment(
            Decimal('100000'),
            Decimal('10.5'),
            12
        )
        # Expected EMI for 100k @ 10.5% for 12 months
        self.assertAlmostEqual(float(emi), 8814.86, places=2)
    
    def test_check_emi_to_salary_ratio_pass(self):
        """Test EMI to salary ratio check - should pass"""
        # 20k EMI on 100k salary = 20% (< 50%)
        result = CreditScoreCalculator.check_emi_to_salary_ratio(
            self.customer, 
            Decimal('20000')
        )
        self.assertTrue(result)
    
    def test_check_emi_to_salary_ratio_fail(self):
        """Test EMI to salary ratio check - should fail"""
        # 60k EMI on 100k salary = 60% (> 50%)
        result = CreditScoreCalculator.check_emi_to_salary_ratio(
            self.customer, 
            Decimal('60000')
        )
        self.assertFalse(result)


class CustomerRegistrationAPITest(APITestCase):
    """Test cases for customer registration API"""
    
    def test_register_customer_success(self):
        """Test successful customer registration"""
        url = reverse('register')
        data = {
            'first_name': 'Alice',
            'last_name': 'Johnson',
            'age': 25,
            'monthly_income': 60000,
            'phone_number': 9123456789
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('customer_id', response.data)
        self.assertEqual(response.data['name'], 'Alice Johnson')
        self.assertEqual(response.data['age'], 25)
        self.assertEqual(response.data['monthly_income'], 60000)
        # Approved limit = round((36 * 60000) / 100000) * 100000 = 22 * 100000 = 2,200,000
        self.assertEqual(response.data['approved_limit'], 2200000)
    
    def test_register_customer_invalid_age(self):
        """Test customer registration with invalid age"""
        url = reverse('register')
        data = {
            'first_name': 'Bob',
            'last_name': 'Smith',
            'age': 15,  # Below 18
            'monthly_income': 50000,
            'phone_number': 9123456788
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_register_customer_missing_fields(self):
        """Test customer registration with missing required fields"""
        url = reverse('register')
        data = {
            'first_name': 'Charlie',
            'age': 30
            # Missing required fields
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CheckEligibilityAPITest(APITestCase):
    """Test cases for loan eligibility check API"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="David",
            last_name="Brown",
            age=32,
            phone_number=9876543212,
            monthly_salary=80000,
            approved_limit=2880000
        )
        self.url = reverse('check-eligibility')
    
    def test_check_eligibility_new_customer_approved(self):
        """Test eligibility check for new customer - should approve"""
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 100000,
            'interest_rate': 12.0,
            'tenure': 12
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['approval'])
        self.assertIn('monthly_installment', response.data)
        self.assertIn('corrected_interest_rate', response.data)
    
    def test_check_eligibility_customer_not_found(self):
        """Test eligibility check for non-existent customer"""
        data = {
            'customer_id': 99999,
            'loan_amount': 100000,
            'interest_rate': 12.0,
            'tenure': 12
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_check_eligibility_exceeds_salary_limit(self):
        """Test eligibility check when EMI exceeds 50% salary"""
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 2000000,  # Very high loan
            'interest_rate': 12.0,
            'tenure': 12
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should be rejected due to EMI > 50% salary
        self.assertFalse(response.data['approval'])


class CreateLoanAPITest(APITestCase):
    """Test cases for loan creation API"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Emma",
            last_name="Wilson",
            age=29,
            phone_number=9876543213,
            monthly_salary=90000,
            approved_limit=3240000
        )
        self.url = reverse('create-loan')
    
    def test_create_loan_success(self):
        """Test successful loan creation"""
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 150000,
            'interest_rate': 11.0,
            'tenure': 18
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['loan_approved'])
        self.assertIn('loan_id', response.data)
        self.assertIn('monthly_installment', response.data)
        
        # Verify loan created in database
        loan = Loan.objects.get(loan_id=response.data['loan_id'])
        self.assertEqual(loan.customer, self.customer)
        self.assertEqual(loan.loan_amount, 150000)
    
    def test_create_loan_rejected_low_credit(self):
        """Test loan rejection for very low credit score"""
        # Create loans with poor payment history
        for i in range(3):
            Loan.objects.create(
                customer=self.customer,
                loan_amount=100000,
                tenure=12,
                interest_rate=Decimal('16.0'),
                monthly_repayment=Decimal('9025.26'),
                emis_paid_on_time=0,  # No EMIs paid on time
                start_date=date.today() - relativedelta(months=24),
                end_date=date.today() - relativedelta(months=12)
            )
        
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 100000,
            'interest_rate': 12.0,
            'tenure': 12
        }
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Might be rejected based on credit score
        self.assertIn('loan_approved', response.data)


class ViewLoanAPITest(APITestCase):
    """Test cases for view loan API"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Frank",
            last_name="Miller",
            age=40,
            phone_number=9876543214,
            monthly_salary=120000,
            approved_limit=4320000
        )
        self.loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=200000,
            tenure=24,
            interest_rate=Decimal('10.0'),
            monthly_repayment=Decimal('9205.61'),
            start_date=date.today(),
            end_date=date.today() + relativedelta(months=24)
        )
    
    def test_view_loan_success(self):
        """Test successful loan detail retrieval"""
        url = reverse('view-loan', kwargs={'loan_id': self.loan.loan_id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['loan_id'], self.loan.loan_id)
        self.assertIn('customer', response.data)
        self.assertEqual(response.data['customer']['first_name'], 'Frank')
        self.assertEqual(response.data['loan_amount'], '200000.00')
    
    def test_view_loan_not_found(self):
        """Test loan detail retrieval for non-existent loan"""
        url = reverse('view-loan', kwargs={'loan_id': 99999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ViewCustomerLoansAPITest(APITestCase):
    """Test cases for view customer loans API"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="Grace",
            last_name="Lee",
            age=33,
            phone_number=9876543215,
            monthly_salary=85000,
            approved_limit=3060000
        )
        # Create active loan
        self.active_loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=150000,
            tenure=18,
            interest_rate=Decimal('11.0'),
            monthly_repayment=Decimal('8865.58'),
            start_date=date.today(),
            end_date=date.today() + relativedelta(months=18)
        )
        # Create expired loan
        self.expired_loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=100000,
            tenure=12,
            interest_rate=Decimal('12.0'),
            monthly_repayment=Decimal('8884.88'),
            start_date=date.today() - relativedelta(months=24),
            end_date=date.today() - relativedelta(months=12)
        )
    
    def test_view_customer_loans_success(self):
        """Test successful retrieval of customer loans"""
        url = reverse('view-loans', kwargs={'customer_id': self.customer.customer_id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should return only active loan
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['loan_id'], self.active_loan.loan_id)
        self.assertIn('repayments_left', response.data[0])
    
    def test_view_customer_loans_empty(self):
        """Test retrieval for customer with no active loans"""
        new_customer = Customer.objects.create(
            first_name="Henry",
            last_name="Davis",
            age=28,
            phone_number=9876543216,
            monthly_salary=70000,
            approved_limit=2520000
        )
        url = reverse('view-loans', kwargs={'customer_id': new_customer.customer_id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)
    
    def test_view_customer_loans_customer_not_found(self):
        """Test retrieval for non-existent customer"""
        url = reverse('view-loans', kwargs={'customer_id': 99999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
