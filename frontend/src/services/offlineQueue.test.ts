import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  clearDeliveredOfflineEvents,
  enqueueOfflineEvent,
  flushOfflineQueueWithBackoff,
  loadOfflineQueue,
} from "./offlineQueue";

describe("offlineQueue", () => {
  beforeEach(() => {
    const store: Record<string, string> = {};
    vi.stubGlobal("localStorage", {
      getItem: (key: string) => store[key] ?? null,
      setItem: (key: string, val: string) => {
        store[key] = val;
      },
      removeItem: (key: string) => {
        delete store[key];
      },
    });
  });

  it("queues events with unique id, original timestamp, and queued status", () => {
    const ev1 = enqueueOfflineEvent("GPS_EVENT", "sess-1", { latitude: 12.97, longitude: 77.64 });
    const ev2 = enqueueOfflineEvent("SOS", "sess-1", { trigger_type: "MANUAL_SOS" });

    expect(ev1.client_event_id).not.toBe(ev2.client_event_id);
    expect(ev1.status).toBe("queued");
    expect(ev1.original_timestamp).toBeTruthy();

    const loaded = loadOfflineQueue();
    expect(loaded).toHaveLength(2);
  });

  it("transitions queued events to delivered upon successful sync and clears delivered", async () => {
    const ev = enqueueOfflineEvent("CHECKIN", "sess-1", { reason: "Safe" });

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          delivered_count: 1,
          duplicate_count: 0,
          failed_count: 0,
          results: [
            {
              client_event_id: ev.client_event_id,
              event_type: "CHECKIN",
              status: "DELIVERED",
              detail: "CHECKIN synced",
              original_timestamp: ev.original_timestamp,
            },
          ],
        }),
      })
    );

    const res = await flushOfflineQueueWithBackoff(1);
    expect(res?.delivered_count).toBe(1);
    expect(loadOfflineQueue()[0].status).toBe("delivered");

    clearDeliveredOfflineEvents();
    expect(loadOfflineQueue()).toHaveLength(0);
  });
});
