import { apiRequest } from "../api/client";
import type { QueuedOfflineEvent } from "../types/nirvaa";

const OFFLINE_QUEUE_KEY = "nirvaa_offline_event_queue";

export interface OfflineSyncResponse {
  delivered_count: number;
  duplicate_count: number;
  failed_count: number;
  results: Array<{
    client_event_id: string;
    event_type: string;
    status: "DELIVERED" | "DUPLICATE_IGNORED" | "FAILED";
    detail: string;
    original_timestamp: string;
  }>;
}

export function generateClientEventId(prefix = "evt"): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${prefix}-${crypto.randomUUID()}`;
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function loadOfflineQueue(): QueuedOfflineEvent[] {
  try {
    const raw = localStorage.getItem(OFFLINE_QUEUE_KEY);
    if (!raw) return [];
    return JSON.parse(raw) as QueuedOfflineEvent[];
  } catch {
    return [];
  }
}

export function saveOfflineQueue(items: QueuedOfflineEvent[]): void {
  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(items));
}

export function enqueueOfflineEvent(
  event_type: QueuedOfflineEvent["event_type"],
  session_id: string | null,
  payload: Record<string, unknown>,
  client_event_id?: string
): QueuedOfflineEvent {
  const queue = loadOfflineQueue();
  const item: QueuedOfflineEvent = {
    client_event_id: client_event_id || generateClientEventId(event_type.toLowerCase()),
    session_id,
    event_type,
    original_timestamp: new Date().toISOString(),
    payload,
    status: "queued",
    attempts: 0,
  };
  queue.push(item);
  saveOfflineQueue(queue);
  return item;
}

export async function flushOfflineQueueWithBackoff(
  maxRetries = 3
): Promise<OfflineSyncResponse | null> {
  const queue = loadOfflineQueue();
  const pending = queue.filter((e) => e.status === "queued" || e.status === "failed");
  if (pending.length === 0) return null;

  // Transition pending to "sent" while transmitting
  const sendingQueue = queue.map((e) =>
    e.status === "queued" || e.status === "failed"
      ? { ...e, status: "sent" as const, attempts: e.attempts + 1 }
      : e
  );
  saveOfflineQueue(sendingQueue);

  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      const response = await apiRequest<OfflineSyncResponse>("/offline/sync", {
        method: "POST",
        body: JSON.stringify({
          events: pending.map((p) => ({
            client_event_id: p.client_event_id,
            session_id: p.session_id,
            event_type: p.event_type,
            original_timestamp: p.original_timestamp,
            payload: p.payload,
          })),
        }),
      });

      const statusMap = new Map(response.results.map((r) => [r.client_event_id, r]));
      const updated = loadOfflineQueue().map((item) => {
        const res = statusMap.get(item.client_event_id);
        if (!res) return item;
        if (res.status === "DELIVERED" || res.status === "DUPLICATE_IGNORED") {
          return { ...item, status: "delivered" as const };
        }
        return { ...item, status: "failed" as const, last_error: res.detail };
      });
      saveOfflineQueue(updated);
      return response;
    } catch (err) {
      if (attempt === maxRetries - 1) {
        const failed = loadOfflineQueue().map((item) =>
          item.status === "sent"
            ? {
                ...item,
                status: "failed" as const,
                last_error: err instanceof Error ? err.message : "Sync failed",
              }
            : item
        );
        saveOfflineQueue(failed);
        throw err;
      }
      await new Promise((resolve) => setTimeout(resolve, 400 * 2 ** attempt));
    }
  }
  return null;
}

export function clearDeliveredOfflineEvents(): void {
  const remaining = loadOfflineQueue().filter((e) => e.status !== "delivered");
  saveOfflineQueue(remaining);
}
