# Smart Campus Platform - Complete Project Documentation

This document provides a comprehensive description of every file, function, and component in the Smart Campus Platform microservices architecture. Use this documentation to perfectly recreate the project.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Infrastructure & Deployment](#infrastructure--deployment)
4. [Backend Services](#backend-services)
5. [Frontend Application](#frontend-application)
6. [API Gateway](#api-gateway)
7. [Database Schemas](#database-schemas)
8. [Security & Authentication](#security--authentication)
9. [Design Patterns](#design-patterns)
10. [File Structure](#file-structure)

---

## Project Overview

**Project Name:** Smart Campus Platform  
**Architecture:** Microservices-based distributed system  
**Technology Stack:**
- Backend: Python 3.11, FastAPI, SQLAlchemy, PostgreSQL
- Frontend: React 18, TypeScript, Vite, TailwindCSS, shadcn/ui
- Message Broker: RabbitMQ
- API Gateway: Nginx
- Containerization: Docker & Docker Compose

**Key Features:**
- User authentication with JWT and role-based access control (RBAC)
- Resource booking system with conflict prevention
- Marketplace with Saga pattern for distributed transactions
- E-learning exam system with Circuit Breaker pattern
- Event-driven notifications via RabbitMQ
- Separate local databases per microservice

---

## Architecture

### High-Level Architecture

```
┌─────────────┐
│   Frontend  │ (React + Vite on port 5173)
│  (Port 5173)│
└──────┬──────┘
       │
       │ HTTP Requests
       ▼
┌─────────────────┐
│  API Gateway    │ (Nginx on port 8080)
│   (Port 8080)   │
└──────┬──────────┘
       │
       ├───► /auth/* ────────► Auth Service (Port 8001)
       ├───► /booking/* ─────► Booking Service (Port 8002)
       ├───► /market/* ──────► Marketplace Service (Port 8003)
       ├───► /learning/* ────► Learning Service (Port 8004)
       └───► /notification/* ► Notification Service (Port 8005)
```

### Service Communication

- **Synchronous:** REST APIs via API Gateway
- **Asynchronous:** RabbitMQ message broker
  - Queue: `market_events` (durable)
  - Marketplace Service publishes events
  - Notification Service consumes events

### Database Architecture

Each microservice has its own isolated PostgreSQL database:
- `auth-db` → Auth Service
- `booking-db` → Booking Service
- `market-db` → Marketplace Service
- `learning-db` → Learning Service
- `notification-db` → Notification Service

---

## Infrastructure & Deployment

### docker-compose.yml

**Location:** Root directory

**Purpose:** Orchestrates all services, databases, and infrastructure components.

**Services Defined:**

1. **frontend**
   - Build: `./frontend`
   - Port: `5173:5173`
   - Environment: `VITE_API_BASE=http://localhost:8080`
   - Depends on: `gateway`
   - Network: `uni-net`

2. **gateway**
   - Build: `./api-gateway`
   - Port: `8080:8080`
   - Depends on: `auth`, `booking`, `market`, `learning`
   - Network: `uni-net`

3. **auth**
   - Build: `./auth-service`
   - Port: `8001:8001`
   - Environment:
     - `DATABASE_URL=postgresql://auth_user:auth_pass@auth-db:5432/auth_db`
     - `JWT_SECRET=supersecretjwt`
   - Depends on: `auth-db` (with healthcheck)
   - Network: `uni-net`

4. **booking**
   - Build: `./booking-service`
   - Port: `8002:8002`
   - Environment:
     - `DATABASE_URL=postgresql://booking_user:booking_pass@booking-db:5432/booking_db`
     - `JWT_SECRET=supersecretjwt`
   - Depends on: `booking-db` (with healthcheck)
   - Network: `uni-net`

5. **market**
   - Build: `./marketplace-service`
   - Port: `8003:8003`
   - Environment:
     - `RABBITMQ_HOST=rabbitmq`
     - `DATABASE_URL=postgresql://market_user:market_pass@market-db:5432/market_db`
     - `JWT_SECRET=supersecretjwt`
   - Depends on: `rabbitmq`, `market-db` (with healthcheck)
   - Network: `uni-net`

6. **learning**
   - Build: `./learning-service`
   - Port: `8004:8004`
   - Environment:
     - `DATABASE_URL=postgresql://learning_user:learning_pass@learning-db:5432/learning_db`
     - `JWT_SECRET=supersecretjwt`
   - Depends on: `rabbitmq`, `learning-db` (with healthcheck)
   - Network: `uni-net`

7. **notification**
   - Build: `./notification-service`
   - Port: `8005:8005`
   - Environment:
     - `RABBITMQ_HOST=rabbitmq`
     - `DATABASE_URL=postgresql://notification_user:notification_pass@notification-db:5432/notification_db`
   - Depends on: `rabbitmq`, `notification-db` (with healthcheck)
   - Network: `uni-net`

8. **rabbitmq**
   - Image: `rabbitmq:3-management`
   - Ports: `5672:5672` (AMQP), `15672:15672` (Management UI)
   - Network: `uni-net`

9. **redis**
   - Image: `redis:alpine`
   - Port: `6379:6379`
   - Network: `uni-net` (optional, for caching)

10. **auth-db, booking-db, market-db, learning-db, notification-db**
    - Image: `postgres:16-alpine`
    - Each has unique credentials and database name
    - Healthcheck: `pg_isready` command
    - Ports: `5433-5437:5432` (mapped to avoid conflicts)

**Network:**
- `uni-net`: Bridge network connecting all services

---

## Backend Services

### 1. Auth Service

**Location:** `auth-service/`

**Port:** 8001

**Purpose:** User authentication, registration, and JWT token management.

#### Files

**main.py**

**Dependencies:**
- `fastapi`: Web framework
- `uvicorn[standard]`: ASGI server
- `pydantic`: Data validation
- `sqlalchemy`: ORM
- `psycopg2-binary`: PostgreSQL driver
- `passlib[bcrypt]`: Password hashing
- `bcrypt==3.2.2`: Password hashing algorithm
- `python-jose[cryptography]`: JWT encoding/decoding
- `python-dotenv`: Environment variable loading
- `email-validator`: Email validation

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string (required)
- `JWT_SECRET`: Secret key for JWT signing (required, no default)

**Constants:**
- `JWT_ALGORITHM = "HS256"`
- `JWT_EXPIRE_MINUTES = 60 * 8` (8 hours)
- `JWT_ISSUER = "auth-service"`
- `JWT_AUDIENCE = "smart-campus"`

**Database Models:**

```python
class UserModel(Base):
    __tablename__ = "users"
    id: Integer (primary key, auto-increment)
    email: String (unique, indexed, not null)
    full_name: String (nullable)
    password_hash: String (not null)
    role: String (not null, default="student")
    created_at: DateTime (default=datetime.utcnow)
```

**Functions:**

1. **init_db()**
   - Purpose: Creates all database tables using SQLAlchemy metadata
   - Called: On service startup via `@app.on_event("startup")`
   - Implementation: `Base.metadata.create_all(bind=engine)`

2. **get_db()**
   - Purpose: Dependency injection for database sessions
   - Returns: Generator yielding SQLAlchemy Session
   - Cleanup: Automatically closes session after request

3. **hash_password(password: str) -> str**
   - Purpose: Hash password using bcrypt
   - Security: Validates password length ≤ 72 bytes (bcrypt limit)
   - Returns: Hashed password string
   - Raises: HTTPException(400) if password > 72 bytes

4. **verify_password(plain: str, hashed: str) -> bool**
   - Purpose: Verify plain password against hash
   - Returns: True if match, False otherwise

5. **create_access_token(data: dict, expires_delta: Optional[timedelta]) -> str**
   - Purpose: Create JWT access token
   - Token Claims:
     - `sub`: User ID
     - `email`: User email
     - `role`: User role
     - `exp`: Expiration timestamp
     - `iat`: Issued at timestamp
     - `iss`: "auth-service"
     - `aud`: "smart-campus"
   - Returns: Encoded JWT string

6. **decode_token(token: str) -> dict**
   - Purpose: Decode and validate JWT token
   - Validates: Signature, expiration, issuer, audience
   - Returns: Decoded payload dictionary
   - Raises: HTTPException(401) if invalid

7. **get_current_user(credentials, db) -> UserModel**
   - Purpose: Extract and validate user from JWT token
   - Process:
     1. Extract token from Authorization header
     2. Decode token
     3. Extract user_id from `sub` claim
     4. Query database for user
   - Returns: UserModel instance
   - Raises: HTTPException(401) if token invalid or user not found

**API Endpoints:**

1. **POST /signup**
   - Request Body: `SignupRequest`
     ```json
     {
       "email": "user@example.com",
       "password": "password123",  // min 8, max 64 chars
       "full_name": "John Doe"  // optional
     }
     ```
   - Response: `TokenResponse`
     ```json
     {
       "access_token": "jwt_token_string",
       "token_type": "bearer",
       "user": {
         "id": 1,
         "email": "user@example.com",
         "full_name": "John Doe",
         "role": "student"
       }
     }
     ```
   - Behavior:
     - Validates email format
     - Validates password length (8-64 chars)
     - Hashes password
     - Creates user with role="student" (no role escalation)
     - Returns JWT token
   - Errors:
     - 400: Email already exists
     - 400: Password too long (>72 bytes)

2. **POST /login**
   - Request Body: `LoginRequest`
     ```json
     {
       "email": "user@example.com",
       "password": "password123"
     }
     ```
   - Response: `TokenResponse` (same as signup)
   - Behavior:
     - Finds user by email (case-insensitive)
     - Verifies password
     - Returns JWT token
   - Errors:
     - 401: Invalid credentials

3. **GET /verify**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "user": {
         "id": 1,
         "email": "user@example.com",
         "full_name": "John Doe",
         "role": "student"
       }
     }
     ```
   - Purpose: Verify token validity and return user info

4. **GET /me**
   - Headers: `Authorization: Bearer <token>`
   - Response: Same as `/verify`
   - Purpose: Get current authenticated user info

**CORS Configuration:**
- Origins: `["http://localhost:5173"]`
- Credentials: Allowed
- Methods: All (`*`)
- Headers: All (`*`)

**Dockerfile:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

---

### 2. Booking Service

**Location:** `booking-service/`

**Port:** 8002

**Purpose:** Resource (room/lab) booking with conflict detection.

#### Files

**main.py**

**Dependencies:**
- `fastapi`
- `uvicorn[standard]`
- `pydantic`
- `sqlalchemy`
- `psycopg2-binary`
- `python-jose[cryptography]`
- `python-dotenv`

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string (required)
- `JWT_SECRET`: JWT secret (default: "supersecretjwt")

**Constants:**
- `JWT_ALGORITHM = "HS256"`
- `JWT_ISSUER = "auth-service"`
- `JWT_AUDIENCE = "smart-campus"`

**Database Models:**

1. **Resource**
   ```python
   __tablename__ = "resources"
   id: Integer (primary key)
   name: String (unique, indexed, not null)
   type: String (nullable)
   capacity: Integer (nullable)
   status: String (not null, default="active")
   created_at: DateTime (default=datetime.utcnow)
   ```

2. **BookingModel**
   ```python
   __tablename__ = "bookings"
   id: Integer (primary key)
   resource_id: Integer (foreign key → resources.id)
   user_id: Integer (not null)
   title: String (nullable)
   start_time: DateTime (not null)
   end_time: DateTime (not null)
   status: String (not null, default="confirmed")
   created_at: DateTime (default=datetime.utcnow)
   ```

**Functions:**

1. **init_db()**
   - Creates database tables

2. **get_db()**
   - Database session dependency

3. **decode_token(token: str) -> dict**
   - Validates JWT with issuer and audience
   - Returns payload or raises 401

4. **get_current_user(credentials) -> int**
   - Extracts user_id from JWT token
   - Returns: User ID as integer

**API Endpoints:**

1. **POST /book**
   - Request Body: `Booking`
     ```json
     {
       "room": "Conference Room A",
       "start": "2025-12-05T10:00:00Z",
       "end": "2025-12-05T11:00:00Z",
       "title": "Team Meeting"  // optional
     }
     ```
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "status": "success",
       "booking_id": 123
     }
     ```
   - Behavior:
     1. Finds resource by name
     2. Parses ISO datetime strings
     3. Validates end_time > start_time
     4. Checks for overlapping confirmed bookings:
        - Query: `start_time < end AND end_time > start`
     5. Creates booking with status="confirmed"
   - Errors:
     - 404: Room not found
     - 400: End time ≤ start time
     - 409: Room already booked (conflict detected)

2. **GET /bookings**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "bookings": [
         {
           "id": 123,
           "room": "Conference Room A",
           "title": "Team Meeting",
           "start_time": "2025-12-05T10:00:00",
           "end_time": "2025-12-05T11:00:00",
           "status": "confirmed"
         }
       ]
     }
     ```
   - Behavior: Returns all bookings for authenticated user, ordered by start_time DESC

3. **GET /rooms**
   - Response:
     ```json
     {
       "rooms": [
         {
           "id": 1,
           "name": "Conference Room A",
           "type": "conference",
           "capacity": 20,
           "status": "active"
         }
       ]
     }
     ```
   - Behavior: Returns all resources/rooms, ordered by name ASC

**CORS Configuration:** Same as auth-service

**Dockerfile:** Same structure as auth-service, port 8002

---

### 3. Marketplace Service

**Location:** `marketplace-service/`

**Port:** 8003

**Purpose:** Product marketplace with Saga pattern for order processing.

#### Files

**main.py**

**Dependencies:**
- `fastapi`
- `uvicorn[standard]`
- `pika`: RabbitMQ client
- `pydantic`
- `sqlalchemy`
- `psycopg2-binary`
- `python-jose[cryptography]`
- `python-dotenv`

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string (required)
- `JWT_SECRET`: JWT secret (default: "supersecretjwt")
- `RABBITMQ_HOST`: RabbitMQ hostname (default: "rabbitmq")

**Database Models:**

1. **Product**
   ```python
   __tablename__ = "products"
   id: Integer (primary key)
   vendor_id: Integer (nullable)
   name: String (not null)
   description: String (nullable)
   price: Float (not null)
   stock: Integer (not null, default=0)
   status: String (not null, default="active")
   created_at: DateTime (default=datetime.utcnow)
   ```

2. **Order**
   ```python
   __tablename__ = "orders"
   id: Integer (primary key)
   buyer_id: Integer (not null)
   product_id: Integer (foreign key → products.id)
   quantity: Integer (not null)
   total_price: Float (not null)
   status: String (not null, default="pending")
   created_at: DateTime (default=datetime.utcnow)
   ```

**Functions:**

1. **init_db()**: Creates tables

2. **get_db()**: Database session dependency

3. **decode_token(token: str) -> dict**: JWT validation

4. **get_current_user(credentials) -> int**: Extract user_id

5. **publish_event(event: dict)**
   - Purpose: Publish event to RabbitMQ
   - Queue: `market_events` (durable)
   - Process:
     1. Connect to RabbitMQ
     2. Declare queue (durable=True)
     3. Publish JSON-encoded event
     4. Close connection
   - Events Published:
     - `{"type": "ORDER_CONFIRMED", "order_id": int, "user": int}`
     - `{"type": "ORDER_CANCELLED", "order_id": int, "user": int}`

**Saga Pattern Implementation:**

The `/order` endpoint implements a choreography-based Saga:

1. **Step 1: Create Pending Order**
   - Insert order with status="pending"
   - Flush to get order_id

2. **Step 2: Reserve Stock**
   - Check stock availability
   - If insufficient → Compensation: Set order status="cancelled", publish ORDER_CANCELLED event, raise 409
   - If sufficient → Decrement stock atomically

3. **Step 3: Confirm Order**
   - Set order status="confirmed"
   - Commit transaction
   - Publish ORDER_CONFIRMED event

4. **Compensation Logic:**
   - On any failure: Set order status="cancelled", publish ORDER_CANCELLED event

**API Endpoints:**

1. **GET /products**
   - Response:
     ```json
     {
       "products": [
         {
           "id": 1,
           "name": "Textbook",
           "description": "Calculus textbook",
           "price": 25.99,
           "stock": 10,
           "status": "active"
         }
       ]
     }
     ```
   - Behavior: Returns all products, ordered by created_at DESC

2. **POST /order**
   - Request Body: `OrderReq`
     ```json
     {
       "product_id": 1,
       "quantity": 1  // optional, default=1
     }
     ```
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "order_id": 123,
       "state": "CONFIRMED",
       "total_price": 25.99
     }
     ```
   - Behavior: Implements Saga pattern (see above)
   - Errors:
     - 404: Product not found
     - 409: Out of stock

3. **GET /orders**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "orders": [
         {
           "id": 123,
           "status": "confirmed",
           "quantity": 1,
           "total_price": 25.99,
           "created_at": "2025-12-05T10:00:00"
         }
       ]
     }
     ```
   - Behavior: Returns all orders for authenticated user, ordered by created_at DESC

**CORS Configuration:** Same as auth-service

**Dockerfile:** Same structure, port 8003

---

### 4. Learning Service

**Location:** `learning-service/`

**Port:** 8004

**Purpose:** E-learning exam management with Circuit Breaker pattern.

#### Files

**main.py**

**Dependencies:**
- `fastapi`
- `uvicorn[standard]`
- `requests`: HTTP client for notification calls
- `pybreaker`: Circuit Breaker implementation
- `pydantic`
- `sqlalchemy`
- `psycopg2-binary`
- `python-jose[cryptography]`
- `python-dotenv`

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string (required)
- `JWT_SECRET`: JWT secret (default: "supersecretjwt")

**Constants:**
- `NOTIF_URL = "http://notification:8005/notify"`
- `circuit = pybreaker.CircuitBreaker(fail_max=3, reset_timeout=10)`
  - `fail_max=3`: Opens circuit after 3 consecutive failures
  - `reset_timeout=10`: Retry after 10 seconds

**Database Models:**

1. **Exam**
   ```python
   __tablename__ = "exams"
   id: Integer (primary key)
   title: String (not null)
   description: Text (nullable)
   state: String (not null, default="draft")
   creator_id: Integer (not null)
   created_at: DateTime (default=datetime.utcnow)
   ```

2. **ExamSubmission**
   ```python
   __tablename__ = "exam_submissions"
   id: Integer (primary key)
   exam_id: Integer (foreign key → exams.id)
   student_id: Integer (not null)
   answers_json: Text (nullable)
   score: Integer (nullable)
   status: String (not null, default="submitted")
   created_at: DateTime (default=datetime.utcnow)
   ```

**Functions:**

1. **init_db()**: Creates tables

2. **get_db()**: Database session dependency

3. **decode_token(token: str) -> dict**: JWT validation

4. **get_current_user(credentials) -> int**: Extract user_id

**Circuit Breaker Implementation:**

The `/start-exam` endpoint uses Circuit Breaker to protect calls to notification-service:

```python
@circuit
def call_notify():
    return requests.post(NOTIF_URL, json={"msg": "Exam started", "user_id": str(user_id)})
```

**States:**
- **Closed**: Normal operation, requests pass through
- **Open**: Circuit opened after 3 failures, requests immediately fail
- **Half-Open**: After reset_timeout, allows one test request

**API Endpoints:**

1. **POST /start-exam**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "status": "notified"  // or "circuit_open", "notification_failed", "notify_error"
     }
     ```
   - Behavior:
     1. Calls notification-service via Circuit Breaker
     2. If circuit open → Returns `{"status": "circuit_open"}`
     3. If notification succeeds → Returns `{"status": "notified"}`
     4. If notification fails → Returns error status

2. **GET /exams**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "exams": [
         {
           "id": 1,
           "title": "Midterm Exam",
           "description": "Calculus midterm",
           "state": "active"
         }
       ]
     }
     ```
   - Behavior: Returns all exams, ordered by created_at DESC

3. **GET /exams/{exam_id}**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "exam": {
         "id": 1,
         "title": "Midterm Exam",
         "description": "Calculus midterm",
         "state": "active"
       }
     }
     ```
   - Errors: 404 if exam not found

4. **GET /submissions**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "submissions": [
         {
           "id": 1,
           "exam": {
             "id": 1,
             "title": "Midterm Exam"
           },
           "status": "submitted",
           "score": 85,
           "created_at": "2025-12-05T10:00:00"
         }
       ]
     }
     ```
   - Behavior: Returns all submissions for authenticated user, ordered by created_at DESC

**CORS Configuration:** Same as auth-service

**Dockerfile:** Same structure, port 8004

---

### 5. Notification Service

**Location:** `notification-service/`

**Port:** 8005

**Purpose:** Notification management via HTTP and RabbitMQ event consumption.

#### Files

**main.py**

**Dependencies:**
- `fastapi`
- `uvicorn[standard]`
- `pika`: RabbitMQ client
- `pydantic`
- `sqlalchemy`
- `psycopg2-binary`
- `python-jose[cryptography]`
- `python-dotenv`

**Environment Variables:**
- `DATABASE_URL`: PostgreSQL connection string (required)
- `JWT_SECRET`: JWT secret (default: "supersecretjwt")
- `RABBITMQ_HOST`: RabbitMQ hostname (default: "rabbitmq")

**Database Models:**

**Notification**
```python
__tablename__ = "notifications"
id: Integer (primary key)
user_id: Integer (not null)
title: String (not null)
message: String (not null)
type: String (not null, default="info")
read: Boolean (default=False)
created_at: DateTime (default=datetime.utcnow)
source: String (nullable)  // "learning", "market", etc.
```

**Functions:**

1. **init_db()**: Creates tables

2. **get_db()**: Database session dependency

3. **decode_token(token: str) -> dict**: JWT validation

4. **get_current_user(credentials) -> int**: Extract user_id

5. **rabbit_consumer()**
   - Purpose: Background thread consuming RabbitMQ events
   - Queue: `market_events` (durable)
   - Process:
     1. Connect to RabbitMQ
     2. Declare queue
     3. Set up callback function
     4. Start consuming
   - Callback Behavior:
     - Parse JSON event
     - Extract user_id from event
     - Create notification in database
     - Acknowledge message
   - Event Types Handled:
     - `ORDER_CONFIRMED`: Creates success notification
     - `ORDER_CANCELLED`: Creates warning notification
   - Started: On service startup via `threading.Thread(target=rabbit_consumer, daemon=True).start()`

**API Endpoints:**

1. **POST /notify**
   - Request Body: `Msg`
     ```json
     {
       "msg": "Exam started",
       "user_id": 123  // optional
     }
     ```
   - Response:
     ```json
     {
       "ok": true
     }
     ```
   - Behavior:
     - If user_id provided → Creates notification in database with source="learning"
     - Logs message to console
   - Purpose: Called by learning-service via Circuit Breaker

2. **GET /notifications**
   - Headers: `Authorization: Bearer <token>`
   - Response:
     ```json
     {
       "notifications": [
         {
           "id": 1,
           "title": "Order Update",
           "message": "Order ORDER_CONFIRMED: 123",
           "type": "success",
           "read": false,
           "created_at": "2025-12-05T10:00:00",
           "source": "market"
         }
       ]
     }
     ```
   - Behavior: Returns all notifications for authenticated user, ordered by created_at DESC

**CORS Configuration:** Same as auth-service

**Dockerfile:** Same structure, port 8005

---

## API Gateway

**Location:** `api-gateway/`

**Port:** 8080

**Purpose:** Single entry point routing requests to microservices.

### Files

**nginx.conf**

**Structure:**
```nginx
events {}

http {
  server {
    listen 8080;
    
    # Routes for each service
    location /auth/ { ... }
    location /booking/ { ... }
    location /market/ { ... }
    location /learning/ { ... }
    location /notification/ { ... }
    location / { ... }  # Frontend fallback
  }
}
```

**Routing Rules:**

1. **location /auth/**
   - OPTIONS handling: Returns 204 with CORS headers
   - Proxy: `http://auth:8001/`
   - Headers: Host, X-Real-IP, X-Forwarded-For

2. **location /booking/**
   - OPTIONS handling: Same as /auth/
   - Proxy: `http://booking:8002/`

3. **location /market/**
   - OPTIONS handling: Same as /auth/
   - Proxy: `http://market:8003/`

4. **location /learning/**
   - OPTIONS handling: Same as /auth/
   - Proxy: `http://learning:8004/`

5. **location /notification/**
   - OPTIONS handling: Same as /auth/
   - Proxy: `http://notification:8005/`

6. **location /**
   - Proxy: `http://frontend:5173/` (fallback for frontend)

**CORS Headers (for OPTIONS):**
- `Access-Control-Allow-Origin: http://localhost:5173`
- `Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS`
- `Access-Control-Allow-Headers: Authorization, Content-Type`
- `Access-Control-Allow-Credentials: true`

**Dockerfile:**
```dockerfile
FROM nginx:stable
COPY nginx.conf /etc/nginx/nginx.conf
```

---

## Frontend Application

**Location:** `frontend/`

**Port:** 5173

**Technology Stack:**
- React 18.3.1
- TypeScript 5.8.3
- Vite 5.4.19
- React Router DOM 6.30.1
- TailwindCSS 3.4.17
- shadcn/ui components
- TanStack Query 5.83.0

### Key Files

**src/api.ts**

**Purpose:** Centralized API client functions.

**Functions:**

1. **authHeaders()**
   - Purpose: Get authorization headers for API requests
   - Returns: Object with `Content-Type` and `Authorization` (if token exists)
   - Token Source: `localStorage.getItem("auth_token")`

2. **getRooms()**
   - Endpoint: `GET /booking/rooms`
   - Returns: Array of room objects
   - Throws: Error if request fails

3. **getBookings()**
   - Endpoint: `GET /booking/bookings`
   - Returns: Array of booking objects
   - Throws: Error if request fails

4. **bookRoom(payload)**
   - Endpoint: `POST /booking/book`
   - Payload: `{ room: string, start: string, end: string, title?: string }`
   - Returns: Booking response object
   - Throws: Error with detail message if fails

5. **getProducts()**
   - Endpoint: `GET /market/products`
   - Returns: Array of product objects

6. **getOrders()**
   - Endpoint: `GET /market/orders`
   - Returns: Array of order objects

7. **createOrder(payload)**
   - Endpoint: `POST /market/order`
   - Payload: `{ product_id: string, quantity?: number }`
   - Returns: Order response object
   - Throws: Error with detail message

8. **getExams()**
   - Endpoint: `GET /learning/exams`
   - Returns: Array of exam objects

9. **getExam(examId)**
   - Endpoint: `GET /learning/exams/{examId}`
   - Returns: Single exam object

10. **getSubmissions()**
    - Endpoint: `GET /learning/submissions`
    - Returns: Array of submission objects

11. **startExam()**
    - Endpoint: `POST /learning/start-exam`
    - Returns: Status response object
    - Throws: Error if fails

12. **getNotifications()**
    - Endpoint: `GET /notification/notifications`
    - Returns: Array of notification objects

**src/contexts/AuthContext.tsx**

**Purpose:** React context for authentication state management.

**Types:**

```typescript
type Role = 'student' | 'professor' | 'admin';

interface AuthUser {
  id: number;
  email: string;
  full_name?: string | null;
  role: Role;
}

interface AuthContextType {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  signUp: (email: string, password: string, fullName: string) => Promise<{ error: Error | null }>;
  signIn: (email: string, password: string) => Promise<{ error: Error | null }>;
  signOut: () => void;
}
```

**AuthProvider Component:**

**State:**
- `user`: Current authenticated user (from localStorage or null)
- `token`: JWT token (from localStorage or null)
- `loading`: Initial loading state

**useEffect Hook:**
- On mount: Loads token and user from localStorage
- Sets loading to false after initialization

**Functions:**

1. **signUp(email, password, fullName)**
   - Endpoint: `POST /auth/signup`
   - Payload: `{ email, password, full_name: fullName }`
   - On Success:
     - Stores token in localStorage (`auth_token`)
     - Stores user in localStorage (`auth_user`)
     - Updates state
   - Returns: `{ error: null }` or `{ error: Error }`

2. **signIn(email, password)**
   - Endpoint: `POST /auth/login`
   - Payload: `{ email, password }`
   - On Success: Same as signUp
   - Returns: `{ error: null }` or `{ error: Error }`

3. **signOut()**
   - Clears token and user from state
   - Removes `auth_token` and `auth_user` from localStorage

**useAuth Hook:**
- Returns: AuthContextType
- Throws: Error if used outside AuthProvider

**src/App.tsx**

**Purpose:** Main application component with routing.

**Structure:**
```tsx
<QueryClientProvider>
  <AuthProvider>
    <TooltipProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Index />} />
          <Route path="/auth" element={<Auth />} />
          <Route path="/dashboard" element={<DashboardLayout><Dashboard /></DashboardLayout>} />
          <Route path="/dashboard/booking" element={<DashboardLayout><Booking /></DashboardLayout>} />
          <Route path="/dashboard/marketplace" element={<DashboardLayout><Marketplace /></DashboardLayout>} />
          <Route path="/dashboard/learning" element={<DashboardLayout><Learning /></DashboardLayout>} />
          <Route path="/dashboard/notifications" element={<DashboardLayout><Notifications /></DashboardLayout>} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </TooltipProvider>
  </AuthProvider>
</QueryClientProvider>
```

**Pages:**

1. **Index** (`src/pages/Index.tsx`): Landing page
2. **Auth** (`src/pages/Auth.tsx`): Login/Signup form
3. **Dashboard** (`src/pages/Dashboard.tsx`): Main dashboard
4. **Booking** (`src/pages/Booking.tsx`): Room booking interface
5. **Marketplace** (`src/pages/Marketplace.tsx`): Product marketplace
6. **Learning** (`src/pages/Learning.tsx`): Exam management
7. **Notifications** (`src/pages/Notifications.tsx`): Notification center
8. **NotFound** (`src/pages/NotFound.tsx`): 404 page

**src/pages/Booking.tsx**

**Features:**
- Fetches rooms via `getRooms()`
- Fetches user bookings via `getBookings()`
- Creates bookings via `bookRoom()`
- Displays room cards with booking dialog
- Shows user's booking history

**src/pages/Marketplace.tsx**

**Features:**
- Fetches products via `getProducts()`
- Fetches orders via `getOrders()`
- Creates orders via `createOrder()`
- Displays product grid
- Shows order history

**src/pages/Learning.tsx**

**Features:**
- Fetches exams via `getExams()`
- Fetches submissions via `getSubmissions()`
- Starts exams via `startExam()`
- Displays exam cards
- Shows submission results

**src/pages/Notifications.tsx**

**Features:**
- Fetches notifications via `getNotifications()`
- Displays notification list
- Marks notifications as read (UI only, backend TODO)

**package.json**

**Key Dependencies:**
- `react`, `react-dom`: UI framework
- `react-router-dom`: Routing
- `@tanstack/react-query`: Data fetching
- `lucide-react`: Icons
- `tailwindcss`: Styling
- `@radix-ui/*`: UI component primitives
- `zod`: Schema validation
- `date-fns`: Date utilities

**Scripts:**
- `dev`: Start Vite dev server
- `build`: Build for production
- `lint`: Run ESLint

**Dockerfile:**
```dockerfile
FROM node:22-alpine
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
```

---

## Database Schemas

### auth-db (Auth Service)

**Table: users**
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    full_name VARCHAR,
    password_hash VARCHAR NOT NULL,
    role VARCHAR NOT NULL DEFAULT 'student',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
```

### booking-db (Booking Service)

**Table: resources**
```sql
CREATE TABLE resources (
    id SERIAL PRIMARY KEY,
    name VARCHAR UNIQUE NOT NULL,
    type VARCHAR,
    capacity INTEGER,
    status VARCHAR NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_resources_name ON resources(name);
```

**Table: bookings**
```sql
CREATE TABLE bookings (
    id SERIAL PRIMARY KEY,
    resource_id INTEGER NOT NULL REFERENCES resources(id),
    user_id INTEGER NOT NULL,
    title VARCHAR,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    status VARCHAR NOT NULL DEFAULT 'confirmed',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### market-db (Marketplace Service)

**Table: products**
```sql
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    vendor_id INTEGER,
    name VARCHAR NOT NULL,
    description VARCHAR,
    price FLOAT NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    status VARCHAR NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Table: orders**
```sql
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    buyer_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    total_price FLOAT NOT NULL,
    status VARCHAR NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### learning-db (Learning Service)

**Table: exams**
```sql
CREATE TABLE exams (
    id SERIAL PRIMARY KEY,
    title VARCHAR NOT NULL,
    description TEXT,
    state VARCHAR NOT NULL DEFAULT 'draft',
    creator_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Table: exam_submissions**
```sql
CREATE TABLE exam_submissions (
    id SERIAL PRIMARY KEY,
    exam_id INTEGER NOT NULL REFERENCES exams(id),
    student_id INTEGER NOT NULL,
    answers_json TEXT,
    score INTEGER,
    status VARCHAR NOT NULL DEFAULT 'submitted',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### notification-db (Notification Service)

**Table: notifications**
```sql
CREATE TABLE notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title VARCHAR NOT NULL,
    message VARCHAR NOT NULL,
    type VARCHAR NOT NULL DEFAULT 'info',
    read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source VARCHAR
);
```

---

## Security & Authentication

### JWT Token Structure

**Header:**
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

**Payload:**
```json
{
  "sub": 123,  // User ID
  "email": "user@example.com",
  "role": "student",
  "exp": 1736200000,  // Expiration timestamp
  "iat": 1736196400,  // Issued at timestamp
  "iss": "auth-service",
  "aud": "smart-campus"
}
```

**Signature:** HMAC SHA256 with JWT_SECRET

### Token Validation

All services validate tokens with:
- Signature verification
- Expiration check
- Issuer validation (`iss == "auth-service"`)
- Audience validation (`aud == "smart-campus"`)

### Password Security

- Hashing: bcrypt (via passlib)
- Minimum length: 8 characters
- Maximum length: 64 characters (validated), 72 bytes (enforced)
- No role escalation: All signups default to "student" role

### CORS Configuration

- Allowed Origin: `http://localhost:5173`
- Credentials: Allowed
- Methods: All (`*`)
- Headers: All (`*`)

---

## Design Patterns

### 1. Saga Pattern (Marketplace Service)

**Type:** Choreography-based Saga

**Implementation:** `/order` endpoint in marketplace-service

**Steps:**
1. Create pending order
2. Reserve inventory (decrement stock)
3. Confirm order OR cancel with compensation

**Compensation:** On failure, order status set to "cancelled" and event published

**Events:**
- `ORDER_CONFIRMED`: Published on success
- `ORDER_CANCELLED`: Published on failure

### 2. Circuit Breaker Pattern (Learning Service)

**Library:** `pybreaker`

**Configuration:**
- `fail_max=3`: Opens after 3 consecutive failures
- `reset_timeout=10`: Retry after 10 seconds

**Usage:** Protects HTTP calls to notification-service in `/start-exam` endpoint

**States:**
- Closed: Normal operation
- Open: Circuit open, requests fail immediately
- Half-Open: Testing recovery

### 3. Observer Pattern (Notification Service)

**Implementation:** RabbitMQ event consumption

**Publisher:** Marketplace Service
**Subscriber:** Notification Service

**Events Observed:**
- `ORDER_CONFIRMED`
- `ORDER_CANCELLED`

**Action:** Creates notification records in database

---

## File Structure

```
shalapsPy/
├── docker-compose.yml          # Service orchestration
├── README.md                   # Project overview
├── learning_report.md          # Learning documentation
│
├── api-gateway/
│   ├── Dockerfile             # Nginx container
│   └── nginx.conf             # Routing configuration
│
├── auth-service/
│   ├── Dockerfile             # Python container
│   ├── main.py               # FastAPI application
│   └── requirements.txt     # Python dependencies
│
├── booking-service/
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
│
├── marketplace-service/
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
│
├── learning-service/
│   ├── Dockerfile
│   ├── main.py
│   ├── init_db.py            # Optional DB init script
│   └── requirements.txt
│
├── notification-service/
│   ├── Dockerfile
│   ├── main.py
│   ├── init_db.py            # Optional DB init script
│   └── requirements.txt
│
└── frontend/
    ├── Dockerfile            # Node.js container
    ├── package.json          # NPM dependencies
    ├── vite.config.ts        # Vite configuration
    ├── tailwind.config.ts    # TailwindCSS configuration
    ├── tsconfig.json         # TypeScript configuration
    └── src/
        ├── main.tsx          # Entry point
        ├── App.tsx           # Root component
        ├── api.ts            # API client functions
        ├── contexts/
        │   └── AuthContext.tsx  # Auth state management
        ├── pages/
        │   ├── Index.tsx
        │   ├── Auth.tsx
        │   ├── Dashboard.tsx
        │   ├── Booking.tsx
        │   ├── Marketplace.tsx
        │   ├── Learning.tsx
        │   ├── Notifications.tsx
        │   └── NotFound.tsx
        ├── components/
        │   ├── layout/
        │   │   ├── AppSidebar.tsx
        │   │   └── DashboardLayout.tsx
        │   └── ui/           # shadcn/ui components
        └── integrations/
            └── supabase/     # Deprecated (kept for compatibility)
```

---

## Environment Variables

### Root .env (for docker-compose)

No required variables (all secrets are hardcoded in docker-compose.yml for development).

**Optional:**
- `SUPABASE_URL`: Not used (Supabase removed)
- `SUPABASE_ANON_KEY`: Not used
- `SUPABASE_SERVICE_KEY`: Not used

### Frontend .env (optional, for local dev)

```env
VITE_API_BASE=http://localhost:8080
```

---

## Running the Project

### Prerequisites

- Docker Desktop installed
- Docker Compose installed

### Steps

1. **Clone/Navigate to project directory**

2. **Start all services:**
   ```bash
   docker-compose up --build
   ```

3. **Access services:**
   - Frontend: http://localhost:5173
   - API Gateway: http://localhost:8080
   - RabbitMQ Management: http://localhost:15672 (guest/guest)
   - Auth Service: http://localhost:8001
   - Booking Service: http://localhost:8002
   - Marketplace Service: http://localhost:8003
   - Learning Service: http://localhost:8004
   - Notification Service: http://localhost:8005

4. **Test Flow:**
   - Sign up: POST http://localhost:8080/auth/signup
   - Login: POST http://localhost:8080/auth/login
   - Get token from response
   - Use token in Authorization header for protected endpoints

---

## API Endpoints Summary

### Auth Service (http://localhost:8080/auth/)

- `POST /signup` - Create user account
- `POST /login` - Authenticate user
- `GET /verify` - Verify token (requires auth)
- `GET /me` - Get current user (requires auth)

### Booking Service (http://localhost:8080/booking/)

- `GET /rooms` - List all rooms
- `POST /book` - Create booking (requires auth)
- `GET /bookings` - Get user bookings (requires auth)

### Marketplace Service (http://localhost:8080/market/)

- `GET /products` - List all products
- `POST /order` - Create order (requires auth, Saga pattern)
- `GET /orders` - Get user orders (requires auth)

### Learning Service (http://localhost:8080/learning/)

- `GET /exams` - List all exams (requires auth)
- `GET /exams/{exam_id}` - Get exam details (requires auth)
- `POST /start-exam` - Start exam (requires auth, Circuit Breaker)
- `GET /submissions` - Get user submissions (requires auth)

### Notification Service (http://localhost:8080/notification/)

- `POST /notify` - Create notification (internal)
- `GET /notifications` - Get user notifications (requires auth)

---

## Key Implementation Details

### Database Initialization

All services use SQLAlchemy's `Base.metadata.create_all()` on startup to create tables automatically. No manual migrations required for development.

### JWT Secret

**IMPORTANT:** In production, change `JWT_SECRET` from "supersecretjwt" to a strong random secret. All services must use the same secret.

### RabbitMQ Queue

- Queue name: `market_events`
- Durability: `durable=True`
- Exchange: Default (empty string)
- Routing key: `market_events`

### Error Handling

- All services return consistent error format: `{"detail": "error message"}`
- HTTP status codes:
  - 200: Success
  - 400: Bad request
  - 401: Unauthorized
  - 404: Not found
  - 409: Conflict (e.g., booking conflict, out of stock)
  - 500: Internal server error

### Logging

- Services log to stdout/stderr (visible in docker-compose logs)
- Notification service logs RabbitMQ events
- Learning service logs Circuit Breaker state changes

---

## Testing Checklist

1. ✅ User can sign up and receive JWT token
2. ✅ User can login with credentials
3. ✅ User can view available rooms
4. ✅ User can create booking (with conflict detection)
5. ✅ User can view their bookings
6. ✅ User can view products
7. ✅ User can create order (Saga pattern)
8. ✅ Order events published to RabbitMQ
9. ✅ Notifications created from RabbitMQ events
10. ✅ User can start exam (Circuit Breaker protects notification call)
11. ✅ User can view exams and submissions
12. ✅ User can view notifications
13. ✅ CORS works for all endpoints
14. ✅ JWT validation works across all services

