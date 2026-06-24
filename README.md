# Rivyou — Product Search API

A Django REST Framework backend for Rivyou's product discovery platform with **JWT authentication** and a **three-tier relevance-ranked search engine**.

## The Challenge

The dataset contains 1,000 products across 3 categories (Smartphones, Chargers, Back Covers). ~100 chargers and back covers are misleadingly tagged with "Smartphones" for marketing. The search API must be smart enough to **rank actual smartphones first**.

## Tech Stack

- **Backend:** Django 6 + Django REST Framework
- **Database:** PostgreSQL
- **Authentication:** JWT (`djangorestframework-simplejwt`)
- **API Docs:** Swagger UI (`drf-spectacular`)

## Quick Start

### Prerequisites
- Python 3.12+
- PostgreSQL running locally

### Setup

```bash
# Clone the repo
git clone https://github.com/<your-username>/rivyou.git
cd rivyou

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt

# Create PostgreSQL database
createdb rivyou

# Configure database (optional — defaults to localhost:5432, user: postgres)
export DB_NAME=rivyou
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_HOST=localhost
export DB_PORT=5432

# Run migrations
python manage.py migrate

# Load product data (1,000 products from CSV)
python manage.py load_products --clear

# Start the server
python manage.py runserver
```

### Using SQLite (no PostgreSQL required)
```bash
# Set environment variable before running
export DB_ENGINE=sqlite3    # Linux/Mac
set DB_ENGINE=sqlite3       # Windows

python manage.py migrate
python manage.py load_products --clear
python manage.py runserver
```

## API Endpoints

### Authentication (Public)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register a new user |
| POST | `/api/auth/login` | Login and get JWT token |
| POST | `/api/auth/logout` | Logout (blacklist token) |

### Products (Protected — requires `Authorization: Bearer <token>`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/search?q=<query>&limit=20` | **Relevance-ranked search** |
| GET | `/api/products/<id>` | Get product by ID |
| GET | `/api/products/category/<category>` | List products by category |
| POST | `/api/products/` | Create product (admin only) |

### API Documentation

| Endpoint | Description |
|----------|-------------|
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc |

## Search Ranking System

The search uses a **three-tier relevance ranking**:

| Tier | Match Type | Score Range | Example |
|------|-----------|-------------|---------|
| **1 (Highest)** | Category match | 0.90 – 1.00 | Query "smartphone" → `category == "Smartphones"` |
| **2 (Medium)** | Tag match | 0.50 – 0.70 | Query "smartphone" → charger tagged "Smartphones" |
| **3 (Lowest)** | Name/Description match | 0.10 – 0.40 | Query "pro" → "iPhone 15 **Pro**" |

**Key features:**
- Case-insensitive search
- Partial matching (`"phone"` → matches `"smartphone"`)
- Fuzzy matching for typos (`"smartphne"` → `"smartphone"`)
- Category filtering
- Pagination

### Example Response
```json
{
  "query": "smartphone",
  "total_results": 430,
  "returned": 5,
  "results": [
    {
      "id": 1,
      "product_name": "Pixel 8 Pro Variant 0",
      "category": "Smartphones",
      "tags": ["camera", "5g", "fast-charging"],
      "relevance_score": 0.90,
      "rank_reason": "Category match"
    }
  ]
}
```

## Running Tests

```bash
python manage.py test --verbosity=2
```

**24 tests** covering:
- Search ranking (smartphones ranked before tagged chargers)
- Tier score ordering
- Case-insensitive & partial matching
- Auth (register, login, logout)
- CRUD operations
- Access control (401 for unauthenticated)

## Project Structure

```
rivyou/
├── config/             # Django project settings
│   ├── settings.py     # DB, JWT, DRF configuration
│   ├── urls.py         # Root URL routing
│   └── wsgi.py
├── users/              # Authentication app
│   ├── serializers.py  # Register/Login serializers
│   ├── views.py        # Auth views
│   └── tests.py        # Auth tests
├── products/           # Products app
│   ├── models.py       # Product model (JSONField tags)
│   ├── search.py       # ⭐ 3-tier ranking algorithm
│   ├── views.py        # Search + CRUD views
│   ├── tests.py        # Search ranking tests
│   └── management/commands/
│       └── load_products.py  # CSV data importer
├── products_data.csv   # Dataset (1,000 products)
├── manage.py
└── requirements.txt
```
