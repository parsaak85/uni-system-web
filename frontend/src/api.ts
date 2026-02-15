const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8080";

function authHeaders() {
  const token = localStorage.getItem("auth_token");
  return token
    ? {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      }
    : { "Content-Type": "application/json" };
}

// Booking API
export async function getRooms() {
  const r = await fetch(`${API_BASE}/booking/rooms`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch rooms");
  const data = await r.json();
  return data.rooms || [];
}

export async function createRoom(payload: {
  name: string;
  type?: string;
  capacity?: number;
}) {
  const r = await fetch(`${API_BASE}/booking/rooms`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Room creation failed");
  }
  return r.json();
}

export async function deleteRoom(roomId: string | number) {
  const r = await fetch(`${API_BASE}/booking/rooms/${roomId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Room deletion failed");
  }
  return r.json();
}

export async function getBookings() {
  const r = await fetch(`${API_BASE}/booking/bookings`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch bookings");
  const data = await r.json();
  return data.bookings || [];
}

export async function bookRoom(payload: { room: string; start: string; end: string; title?: string }) {
  const r = await fetch(`${API_BASE}/booking/book`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Booking failed");
  }
  return r.json();
}

export async function cancelBooking(bookingId: string | number) {
  const r = await fetch(`${API_BASE}/booking/bookings/${bookingId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Booking cancellation failed");
  }
  return r.json();
}

// Marketplace API
export async function getProducts() {
  const r = await fetch(`${API_BASE}/market/products`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch products");
  const data = await r.json();
  return data.products || [];
}

export async function getOrders() {
  const r = await fetch(`${API_BASE}/market/orders`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch orders");
  const data = await r.json();
  return data.orders || [];
}

export async function createOrder(payload: { product_id: string | number; quantity?: number }) {
  const r = await fetch(`${API_BASE}/market/order`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({
      product_id: typeof payload.product_id === 'string' ? parseInt(payload.product_id) : payload.product_id,
      quantity: payload.quantity || 1,
    }),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Order failed");
  }
  return r.json();
}

export async function createProduct(payload: {
  name: string;
  description?: string;
  price: number;
  stock?: number;
  category?: string;
  image_url?: string;
}) {
  const r = await fetch(`${API_BASE}/market/product`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Product creation failed");
  }
  return r.json();
}

// Learning API
export async function getExams() {
  const r = await fetch(`${API_BASE}/learning/exams`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch exams");
  const data = await r.json();
  return data.exams || [];
}

export async function getExam(examId: string) {
  const r = await fetch(`${API_BASE}/learning/exams/${examId}`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch exam");
  const data = await r.json();
  return data.exam;
}

export async function getSubmissions() {
  const r = await fetch(`${API_BASE}/learning/submissions`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch submissions");
  const data = await r.json();
  return data.submissions || [];
}

export async function startExam() {
  const r = await fetch(`${API_BASE}/learning/start-exam`, {
    method: "POST",
    headers: authHeaders(),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Failed to start exam");
  }
  return r.json();
}

export async function createExam(payload: {
  title: string;
  description?: string;
  duration_minutes?: number;
  start_time?: string;
}) {
  const r = await fetch(`${API_BASE}/learning/exams`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Exam creation failed");
  }
  return r.json();
}

export async function startExamById(examId: string | number) {
  const r = await fetch(`${API_BASE}/learning/exams/${examId}/start`, {
    method: "POST",
    headers: authHeaders(),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Failed to start exam");
  }
  return r.json();
}

// Notifications API
export async function getNotifications() {
  const r = await fetch(`${API_BASE}/notification/notifications`, {
    headers: authHeaders(),
  });
  if (!r.ok) throw new Error("Failed to fetch notifications");
  const data = await r.json();
  return data.notifications || [];
}

// Monitoring API
export async function getShuttleLocation(shuttleId: number) {
  const r = await fetch(`${API_BASE}/monitoring/shuttle/${shuttleId}`, {
    headers: authHeaders(),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Failed to fetch shuttle location");
  }
  return r.json();
}

export async function getAllShuttles() {
  const r = await fetch(`${API_BASE}/monitoring/shuttles`, {
    headers: authHeaders(),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Failed to fetch shuttles");
  }
  return r.json();
}

export async function getRandomShuttle() {
  const r = await fetch(`${API_BASE}/monitoring/location/random`, {
    headers: authHeaders(),
  });
  if (!r.ok) {
    // Monitoring can fail gracefully
    return null;
  }
  return r.json();
}

export async function getServicesHealth() {
  const r = await fetch(`${API_BASE}/monitoring/services/health`, {
    headers: authHeaders(),
  });
  if (!r.ok) {
    // Monitoring can fail gracefully
    return null;
  }
  return r.json();
}

// Marketplace cancellation
export async function cancelOrder(orderId: string | number) {
  const r = await fetch(`${API_BASE}/market/orders/${orderId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!r.ok) {
    const error = await r.json().catch(() => ({}));
    throw new Error(error.detail || "Order cancellation failed");
  }
  return r.json();
}
