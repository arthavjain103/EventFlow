/**
 * Centralized API service layer.
 *
 * All backend traffic goes through `request()`. It attaches the JWT,
 * parses the backend's `{ error: { code, message, details? } }` envelope,
 * and maps HTTP statuses to friendly messages so pages can `catch` once
 * and toast the error. A booking is only treated as successful when the
 * backend confirms it (no optimistic seat math anywhere in the UI).
 *
 * Base URL: VITE_API_URL if set, otherwise relative `/api/...` URLs —
 * Vite's dev/preview proxy forwards them to FastAPI on :8000.
 */

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

const TOKEN_KEY = 'eventflow_token';
export const AUTH_EXPIRED_EVENT = 'eventflow:auth-expired';

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage unavailable (privacy mode) — session simply won't persist */
  }
}

export class ApiError extends Error {
  constructor({ status, code, message, details }) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code || 'UNKNOWN';
    this.details = details || null;
  }
}

const STATUS_MESSAGES = {
  400: 'That request could not be completed. Please check and try again.',
  401: 'Your session has expired. Please log in again.',
  403: 'You do not have permission to do that.',
  404: 'We could not find what you were looking for.',
  409: 'There was a conflict with the current availability. Please refresh and try again.',
  422: 'Please check the highlighted fields and try again.',
  500: 'Something went wrong on our side. Please try again in a moment.',
};

const CODE_MESSAGES = {
  INSUFFICIENT_SEATS: 'Not enough seats are available for that quantity.',
  EVENT_STARTED: 'This event has already started, so booking is closed.',
  EVENT_NOT_FOUND: 'This event is no longer available.',
  EVENT_CODE_EXISTS: 'An event with this event code already exists. Choose a unique code.',
  ALREADY_CANCELLED: 'This booking has already been cancelled.',
  BOOKING_NOT_FOUND: 'We could not find that booking.',
  NOT_AUTHENTICATED: 'Please log in to continue.',
  INVALID_TOKEN: 'Your session has expired. Please log in again.',
  INVALID_CREDENTIALS: 'Incorrect email or password. Please try again.',
  EMAIL_ALREADY_EXISTS: 'An account with this email already exists. Try logging in instead.',
};

function toApiError(status, body) {
  const backendError = body?.error && typeof body.error === 'object' ? body.error : null;
  const code = backendError?.code || (status === 422 ? 'VALIDATION_ERROR' : 'ERROR');
  let message = CODE_MESSAGES[code] || STATUS_MESSAGES[status] || backendError?.message;

  if (status === 422 && Array.isArray(backendError?.details) && backendError.details.length) {
    const first = backendError.details[0];
    const field = String(first?.loc || '')
      .split(' -> ')
      .pop();
    const fieldLabel = field ? field.replace(/_/g, ' ') + ': ' : '';
    message = `${fieldLabel}${first?.msg || 'Invalid value'}`;
  } else if (status === 403 && code === 'FORBIDDEN') {
    message = 'Admin access required. Your account does not have permission to do that.';
  } else if (!message && backendError?.message) {
    message = backendError.message;
  }
  if (!message) message = STATUS_MESSAGES[status] || `Request failed (${status}).`;

  return new ApiError({ status, code, message, details: backendError?.details || null });
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = auth ? getToken() : null;
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError({
      status: 0,
      code: 'NETWORK_ERROR',
      message: 'Could not reach the server. Check that the backend is running, then try again.',
    });
  }

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const error = toApiError(response.status, data);
    if (response.status === 401 && auth) {
      setToken(null);
      window.dispatchEvent(new CustomEvent(AUTH_EXPIRED_EVENT, { detail: error }));
    }
    throw error;
  }
  return data;
}

function qs(params = {}) {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') sp.set(key, String(value));
  });
  const s = sp.toString();
  return s ? `?${s}` : '';
}

export const api = {
  auth: {
    register: (payload) => request('/api/auth/register', { method: 'POST', body: payload, auth: false }),
    login: (payload) => request('/api/auth/login', { method: 'POST', body: payload, auth: false }),
    me: () => request('/api/auth/me'),
  },
  events: {
    list: (params) => request(`/api/events${qs(params)}`),
    search: (params) => request(`/api/events/search${qs(params)}`),
    get: (id) => request(`/api/events/${id}`),
    create: (payload) => request('/api/events', { method: 'POST', body: payload }),
    update: (id, payload) => request(`/api/events/${id}`, { method: 'PUT', body: payload }),
    remove: (id) => request(`/api/events/${id}`, { method: 'DELETE' }),
    addSeats: (id, seats) => request(`/api/events/${id}/add-seats`, { method: 'POST', body: { seats } }),
    book: (id, tickets) => request(`/api/events/${id}/book`, { method: 'POST', body: { tickets } }),
  },
  bookings: {
    mine: () => request('/api/bookings/me'),
    cancel: (id) => request(`/api/bookings/${id}/cancel`, { method: 'POST' }),
    adminList: (params) => request(`/api/bookings${qs(params)}`),
  },
};
