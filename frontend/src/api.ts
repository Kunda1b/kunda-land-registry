const API_BASE = '/api/v1.0.0';

interface ApiMetrics {
  parcels_total?: number;
  titles_total?: number;
  transfers_active?: number;
  verified_properties?: number;
  disputes_open?: number;
}

interface ApiStatus {
  status: string;
  service: string;
  release: { label: string };
}

async function fetchJson<T>(url: string, fallback: T): Promise<T> {
  try {
    const response = await fetch(url);
    if (!response.ok) return fallback;
    return await response.json();
  } catch {
    return fallback;
  }
}

export async function getApiStatus(): Promise<ApiStatus> {
  return fetchJson<ApiStatus>(`${API_BASE}/observability/health`, {
    status: 'unknown',
    service: 'Kunda API',
    release: { label: 'v1.0.0' },
  });
}

export async function getHealthz(): Promise<{ status: string }> {
  return fetchJson('/healthz', { status: 'unknown' });
}

export async function getMetrics(): Promise<ApiMetrics> {
  return fetchJson<ApiMetrics>(`${API_BASE}/observability/metrics`, {});
}

export type { ApiMetrics, ApiStatus };
