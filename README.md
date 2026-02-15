# University Management Platform (UniPortal)

A microservices-based university management platform built with FastAPI and React. The system provides room booking, marketplace, learning/exam management, and notifications.

## 🏗️ Architecture

The platform follows a microservices architecture with:

- **Frontend**: React + TypeScript + Vite
- **Backend**: FastAPI microservices
- **Databases**: PostgreSQL (one per service)
- **Message Queue**: RabbitMQ
- **API Gateway**: Nginx
- **Authentication**: JWT-based auth service

## 📋 Prerequisites

- Docker & Docker Compose installed
- Git (for version control)

## 🚀 Quick Start

1. **Clone the repository**:
```bash
git clone <repository-url>
cd shalapsPy
```

2. **Start all services**:
```bash
docker-compose up --build
```

3. **Access the application**:
   - Frontend: http://localhost:5173
   - API Gateway: http://localhost:8080
   - RabbitMQ Management UI: http://localhost:15672 (guest/guest)

4. **Create your first admin user**:
```bash
cd auth-service
python bootstrap_admin.py --email admin@example.com --password YourPassword123 --name "Admin User" --role admin
```

Or use the bootstrap API endpoint (only works if no admin exists):
```bash
curl -X POST http://localhost:8080/auth/bootstrap-admin \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "YourPassword123",
    "full_name": "Admin User"
  }'
```

## 📁 Project Structure

```
shalapsPy/
├── api-gateway/          # Nginx reverse proxy
├── auth-service/         # Authentication & user management
├── booking-service/      # Room booking management
├── learning-service/     # Exams and learning management
├── marketplace-service/  # Marketplace and orders
├── notification-service/ # Notifications system
├── frontend/            # React frontend application
├── docker-compose.yml   # Docker orchestration
└── README.md
```

## 🔐 User Roles

- **Student**: Can view exams, make bookings, purchase items
- **Professor**: Can create exams, start exams, create rooms for booking
- **Admin**: Full system access - manage users, roles, and all resources

### Creating Users

**First Admin** (choose one method):
- Use bootstrap script: `python auth-service/bootstrap_admin.py --role admin ...`
- Use bootstrap API: `POST /auth/bootstrap-admin` (only if no admin exists)

**Other Users**:
- Sign up via frontend (creates student by default)
- Admin can promote users to professor/admin via Admin Panel

## 🌐 Services

### Frontend (Port 5173)
- React SPA with role-based navigation
- Responsive UI with shadcn/ui components

### API Gateway (Port 8080)
- Routes requests to appropriate microservices
- Handles authentication headers

### Auth Service (Port 8001)
- User authentication and authorization
- JWT token generation and validation
- User role management

**Endpoints**:
- `POST /auth/signup` - Register new user
- `POST /auth/login` - User login
- `GET /auth/me` - Get current user info
- `POST /auth/bootstrap-admin` - Create first admin (if none exists)
- `GET /auth/users` - List users (admin only)
- `PUT /auth/users/{id}/role` - Update user role (admin only)
- `DELETE /auth/users/{id}` - Delete user (admin only)

### Booking Service (Port 8002)
- Room/resource management
- Booking creation and management

**Endpoints**:
- `GET /booking/rooms` - List all rooms
- `POST /booking/rooms` - Create room (professor/admin only)
- `DELETE /booking/rooms/{id}` - Delete room (professor/admin only)
- `POST /booking/book` - Create booking
- `GET /booking/bookings` - Get user's bookings

### Learning Service (Port 8004)
- Exam creation and management
- Exam submissions

**Endpoints**:
- `GET /learning/exams` - List all exams
- `POST /learning/exams` - Create exam (professor/admin only)
- `POST /learning/exams/{id}/start` - Start exam (professor/admin only)
- `GET /learning/exams/{id}` - Get exam details
- `DELETE /learning/exams/{id}` - Delete exam (professor/admin only)
- `GET /learning/submissions` - Get user's submissions

### Marketplace Service (Port 8003)
- Product management
- Order processing

**Endpoints**:
- `GET /market/products` - List products
- `POST /market/product` - Create product
- `POST /market/order` - Create order
- `GET /market/orders` - Get user's orders

### Notification Service (Port 8005)
- Notification management
- Integrates with RabbitMQ

**Endpoints**:
- `POST /notification/notify` - Create notification
- `GET /notification/notifications` - Get user's notifications

## 🗄️ Databases

Each service has its own PostgreSQL database:
- `auth_db` (Port 5433)
- `booking_db` (Port 5434)
- `market_db` (Port 5435)
- `learning_db` (Port 5436)
- `notification_db` (Port 5437)

## 🔧 Configuration

### Environment Variables

The system uses Docker Compose for configuration. Environment variables are set in `docker-compose.yml`.

**Important**: For production, create a `.env` file and use environment variable substitution in `docker-compose.yml`.

Key variables:
- `DATABASE_URL`: PostgreSQL connection string (set per service)
- `JWT_SECRET`: Secret key for JWT tokens (must be same across services)
- `RABBITMQ_HOST`: RabbitMQ host (default: rabbitmq)

### Frontend Environment Variables

If running frontend locally (not in Docker):
```env
VITE_API_BASE=http://localhost:8080
```

## 🧪 Testing the API

1. **Sign up a user**:
```bash
curl -X POST http://localhost:8080/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password123", "full_name": "Test User"}'
```

2. **Login**:
```bash
curl -X POST http://localhost:8080/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password123"}'
```

3. **Use the token** (replace `YOUR_TOKEN`):
```bash
curl -X GET http://localhost:8080/booking/rooms \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🐛 Troubleshooting

### Services not starting
- Check Docker logs: `docker-compose logs <service-name>`
- Ensure ports are not in use
- Verify Docker and Docker Compose are running

### Database connection errors
- Wait for databases to be healthy before services start
- Check database logs: `docker-compose logs auth-db`

### Authentication errors
- Verify JWT_SECRET is the same across all services
- Check token expiration (default: 8 hours)
- Ensure Authorization header format: `Bearer <token>`

### Frontend not connecting
- Verify `VITE_API_BASE` is set correctly
- Check API Gateway is running on port 8080
- Verify CORS settings in backend services

## 📚 Documentation

- [Project Documentation](PROJECT_DOCUMENTATION.md) - Detailed API and architecture docs


