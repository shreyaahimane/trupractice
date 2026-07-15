import { getMyActivity } from "./api";
import type { UserActivityResponse } from "./types";

let cachedActivity: UserActivityResponse | null = null;
let inFlight: Promise<UserActivityResponse> | null = null;

export function getCachedActivity(): UserActivityResponse | null {
  return cachedActivity;
}

export async function fetchActivity(options?: { force?: boolean }): Promise<UserActivityResponse> {
  if (cachedActivity && !options?.force) return cachedActivity;
  if (inFlight && !options?.force) return inFlight;

  inFlight = getMyActivity()
    .then((data) => {
      cachedActivity = data;
      inFlight = null;
      return data;
    })
    .catch((err) => {
      inFlight = null;
      throw err;
    });

  return inFlight;
}

export function clearActivityCache(): void {
  cachedActivity = null;
  inFlight = null;
}
