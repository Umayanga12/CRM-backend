# CRM Backend

A production-ready, multi-tenant CRM backend built with Django and Django REST Framework. This system is designed for high scalability and security, featuring strict data isolation, role-based access control, and seamless integration with AWS S3 for media storage.

## 🚀 Teck Stack

- **Framework**: [Django 4.2+](https://www.djangoproject.com/)
- **API**: [Django REST Framework (DRF)](https://www.django-rest-framework.org/)
- **Authentication**: [SimpleJWT](https://django-rest-framework-simplejwt.readthedocs.io/)
- **Database**: [PostgreSQL](https://www.postgresql.org/)
- **Media Storage**: [AWS S3](https://aws.amazon.com/s3/) (via `django-storages` & `boto3`)
- **Package Management**: [uv](https://github.com/astral-sh/uv)
- **Containerization**: Docker & Docker Compose

## ✨ Key Features

- **Multi-Tenancy**: Complete data isolation using an `Organization` model to ensure tenants only see their own data.
- **Subscription Management**: Tiers for `Basic`, `Pro`, and `Enterprise` with plan-specific limitations.
- **Role-Based Access Control (RBAC)**: Fine-grained permissions for different user roles within an organization.
- **Activity Logging**: Automated tracking of all critical user actions and administrative changes.
- **Soft Delete**: Data recovery and audit-ready architecture using `is_deleted` flags.
- **Advanced Filtering**: Built-in support for complex queries via `django-filter`.

## 🛠️ Getting Started

### Prerequisites

- Python 3.13+
- [uv](https://github.com/astral-sh/uv) installed
- PostgreSQL (or use Docker)

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd crm-backend
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   ```

3. **Configure Environment Variables**:
   Create a `.env` file from the example:
   ```bash
   cp .env.example .env
   ```
   *Update the `.env` file with your database and AWS credentials.*

4. **Run Migrations**:
   ```bash
   python manage.py migrate
   ```

5. **Start Development Server**:
   ```bash
   python manage.py runserver
   ```

## 🐳 Docker Deployment

To run the entire stack (including the database) using Docker:

```bash
docker-compose up --build
```

## 📂 Project Structure

- `apps/`: Contains the Django applications.
  - `organizations/`: Multi-tenancy and subscription management.
  - `users/`: Custom user model and authentication.
  - `crm/`: Core CRM logic (Companies, Contacts, etc.).
  - `activity/`: Activity logging infrastructure.
- `config/`: Project settings and URL routing.
- `core/`: Shared utilities and base classes.
- `tests/`: Automated test suite.

## 📜 License

This project is licensed under the MIT License.
