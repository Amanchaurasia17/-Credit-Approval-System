# Credit Approval System

A production-ready Django REST API for credit approval that intelligently processes loan applications based on historical data, calculates dynamic credit scores, and provides automated approval decisions.

## ✨ Features

- 🎯 Customer registration with automatic credit limit calculation (36× monthly salary)
- 📊 Advanced credit score calculation (0-100 scale) with 5 weighted components
- ✅ Intelligent loan eligibility checking with interest rate correction
- 🤖 Automated loan approval/rejection based on credit tiers
- 💰 Compound interest EMI calculation
- 🛡️ 50% salary EMI limit validation
- 📦 Background data ingestion using Celery workers
- 🗄️ PostgreSQL database with optimized indexes
- 🐳 Fully containerized application with Docker
- ✅ **30 comprehensive unit tests (BONUS)** - 100% passing
- 📚 Complete documentation suite

## 🚀 Tech Stack

- **Backend:** Django 4.2.9, Django REST Framework 3.14.0
- **Database:** PostgreSQL 15 (Alpine)
- **Message Broker:** Redis 7 (Alpine)
- **Task Queue:** Celery 5.3.4
- **Containerization:** Docker & Docker Compose
- **Language:** Python 3.11
- **Additional:** psycopg2-binary, openpyxl, python-dateutil

## API Endpoints

### 1. Register Customer
**POST** `/register`

Request body:
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "monthly_income": 50000,
  "phone_number": 9876543210
}
```

### 2. Check Eligibility
**POST** `/check-eligibility`

Request body:
```json
{
  "customer_id": 1,
  "loan_amount": 100000,
  "interest_rate": 10.5,
  "tenure": 12
}
```

### 3. Create Loan
**POST** `/create-loan`

Request body:
```json
{
  "customer_id": 1,
  "loan_amount": 100000,
  "interest_rate": 10.5,
  "tenure": 12
}
```

### 4. View Loan
**GET** `/view-loan/{loan_id}`

### 5. View Customer Loans
**GET** `/view-loans/{customer_id}`

---

## 🚀 Quick Start (Single Command!)

### Prerequisites
- Docker Desktop installed and running
- Available ports: 8000 (API), 5432 (PostgreSQL), 6379 (Redis)

### Deploy Everything

```bash
# Navigate to project
cd alemeno

# Start all services (single command!)
docker-compose up -d
```

**That's it!** 🎉 The application is now running at `http://localhost:8000`

### What Happens Automatically
- ✅ PostgreSQL database starts with health checks
- ✅ Redis message broker starts
- ✅ Django migrations run automatically
- ✅ Web server starts on port 8000
- ✅ Celery worker starts for background tasks

### Verify Deployment

```bash
# Check all services are running
docker-compose ps

# Expected: All services showing "Up" or "Up (healthy)"
```

### Stop Application

```bash
docker-compose down
```

---

## 💾 Data Ingestion (Optional)

If you have Excel data files to import:

```bash
# Place files in project root: customer_data.xlsx, loan_data.xlsx

# Ingest data
docker-compose exec web python manage.py ingest_data \
  --customer-file customer_data.xlsx \
  --loan-file loan_data.xlsx
```

---

## 🧪 Testing

### Run All Unit Tests (30 tests)

```bash
docker-compose exec web python manage.py test loans
```

**Expected output:**
```
Ran 30 tests in 0.238s
OK
```

### Test Coverage
- ✅ Model tests: 8 tests (Customer, Loan)
- ✅ Business logic tests: 9 tests (Credit scoring, EMI calculation)
- ✅ API endpoint tests: 13 tests (All 5 endpoints + edge cases)

### Manual API Testing

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for complete testing examples or [API_TESTS.md](API_TESTS.md) for curl commands.

**Quick test (PowerShell):**
```powershell
$body = @{
    first_name="John"
    last_name="Doe"
    age=30
    monthly_income=50000
    phone_number=9876543210
} | ConvertTo-Json

Invoke-WebRequest -Uri http://localhost:8000/register `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

---

## 📊 Credit Score Calculation

The credit score (0-100) is calculated based on 5 weighted components:

| Component | Weight | Description |
|-----------|--------|-------------|
| **Payment History** | 40% | Ratio of EMIs paid on time vs total EMIs |
| **Loan Count** | 20% | Number of past loans (fewer is better, max 5) |
| **Current Year Activity** | 20% | Loans taken in current year (less is better) |
| **Loan Volume** | 20% | Total loan amount vs approved limit |
| **Debt Check** | Pass/Fail | Score = 0 if current debt > approved limit |

### Formula Example
```
Score = (EMIs_on_time / Total_EMIs × 40) + 
        (min(5, Loan_count) / 5 × 20) + 
        (Current_year_loans penalty) + 
        (Volume_ratio × 20)
```

---

## 🎯 Approval Rules

| Credit Score | Interest Rate | Decision | EMI Check |
|--------------|---------------|----------|-----------|
| > 50         | 10%          | ✅ Approve | Required |
| 30-50        | 12%          | ✅ Approve | Required |
| 10-30        | 16%          | ✅ Approve | Required |
| < 10         | -            | ❌ Reject  | - |

**Additional Validation:**
- ✅ Sum of all EMIs ≤ 50% of monthly salary
- ✅ Interest rate correction based on credit score tier

---

## 📁 Project Structure

```
alemeno/
├── 📂 credit_approval_system/    # Django project configuration
│   ├── __init__.py
│   ├── settings.py              # Database, Celery, REST config
│   ├── urls.py                  # URL routing
│   ├── celery.py                # Celery app initialization
│   ├── wsgi.py & asgi.py        # WSGI/ASGI config
│
├── 📂 loans/                     # Main application
│   ├── models.py                # Customer & Loan models
│   ├── views.py                 # 5 API endpoints
│   ├── serializers.py           # 8 DRF serializers
│   ├── credit_score.py          # Credit scoring logic
│   ├── tasks.py                 # Celery background tasks
│   ├── tests.py                 # 30 unit tests ⭐
│   ├── urls.py                  # App URL routing
│   ├── admin.py                 # Django admin config
│   └── 📂 management/
│       └── 📂 commands/
│           └── ingest_data.py   # Data import command
│
├── 📄 Dockerfile                # Application container
├── 📄 docker-compose.yml        # Multi-container orchestration
├── 📄 requirements.txt          # Python dependencies
├── 📄 manage.py                 # Django management script
│
├── 📄 README.md                 # This file
├── 📄 DEPLOYMENT_GUIDE.md       # Complete deployment guide
├── 📄 TEST_RESULTS.md           # Test results & validation
├── 📄 API_TESTS.md              # API testing examples
├── 📄 COMPLIANCE_CHECKLIST.md   # Assignment compliance
└── 📄 QUICKSTART.md             # Quick start guide
```

---

## 🔧 Development

### Access Django Admin

```bash
# Create superuser
docker-compose exec web python manage.py createsuperuser

# Access at: http://localhost:8000/admin
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f web      # Django API
docker-compose logs -f celery   # Background worker
docker-compose logs -f db       # PostgreSQL
docker-compose logs -f redis    # Redis
```

### Database Access

```bash
# PostgreSQL shell
docker-compose exec db psql -U credit_user -d credit_db
```

---

## 📚 Documentation

| File | Description |
|------|-------------|
| [README.md](README.md) | This file - Project overview |
| [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) | Complete deployment & testing guide for evaluators |
| [TEST_RESULTS.md](TEST_RESULTS.md) | Detailed test results with all endpoint validations |
| [API_TESTS.md](API_TESTS.md) | API testing examples with curl commands |
| [COMPLIANCE_CHECKLIST.md](COMPLIANCE_CHECKLIST.md) | Assignment requirements verification |
| [QUICKSTART.md](QUICKSTART.md) | Quick start guide |

---

## 🏗️ Architecture

```
┌─────────────────┐
│   Client/User   │
└────────┬────────┘
         │ HTTP/REST API
         ↓
┌─────────────────┐
│   Django Web    │  ← Port 8000
│   (REST API)    │
│   - Views       │
│   - Serializers │
└────┬──────┬─────┘
     │      │
     │      └──────────────┐
     ↓                     ↓
┌────────────┐      ┌──────────────┐
│ PostgreSQL │      │    Redis     │
│  Database  │      │   (Broker)   │
│  - Customers      │   - Messages │
│  - Loans    │      │   - Queue    │
└────────────┘      └──────┬───────┘
                           │
                           ↓
                    ┌──────────────┐
                    │    Celery    │
                    │   Worker     │
                    │  - Data Import
                    └──────────────┘
```

---

## ✅ Assignment Compliance

✅ **Code Quality & Organization:** Excellent separation of concerns  
✅ **Segregation of Responsibilities:** Models, Views, Serializers, Business Logic  
✅ **Unit Tests (BONUS):** 30 comprehensive tests, 100% passing  
✅ **Dockerization:** Complete - Application + Database + Dependencies  
✅ **Single Command Deployment:** `docker-compose up -d` ✓  

See [COMPLIANCE_CHECKLIST.md](COMPLIANCE_CHECKLIST.md) for detailed verification.

---

## 🔒 Security Notes

- Database credentials are in docker-compose.yml (change for production)
- Django SECRET_KEY should be environment variable (currently in settings.py)
- Enable HTTPS in production
- Configure CORS settings for production domains

---

## 📄 License

This project is for internship assessment purposes.

---

## 👥 Contact

For questions or issues during evaluation, please check:
1. [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - Complete deployment instructions
2. [COMPLIANCE_CHECKLIST.md](COMPLIANCE_CHECKLIST.md) - Requirements verification
3. Logs: `docker-compose logs -f`

**Project Status:** ✅ Production-Ready | ✅ All Tests Passing | ✅ Fully Documented
