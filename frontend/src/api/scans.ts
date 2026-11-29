import { apiFetch, apiFetchBlob } from "./client";
import type {
  DashboardStats,
  ScanComparison,
  ScanCreateResponse,
  ScanDetail,
  ScanListResponse,
  ScanStatus,
} from "../types/api";

export function listScans(params?: { limit?: number; offset?: number; status?: ScanStatus | "all"; q?: string }) {
  const search = new URLSearchParams();
  if (params?.limit != null) search.set("limit", String(params.limit));
  if (params?.offset != null) search.set("offset", String(params.offset));
  if (params?.status && params.status !== "all") search.set("status", params.status);
  if (params?.q) search.set("q", params.q);
  const query = search.toString();
  return apiFetch<ScanListResponse>(`/scans${query ? `?${query}` : ""}`);
}

export function getScan(id: string) {
  return apiFetch<ScanDetail>(`/scans/${id}`);
}

export function createScan(url: string) {
  return apiFetch<ScanCreateResponse>("/scans", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export function rescan(id: string) {
  return apiFetch<ScanCreateResponse>(`/scans/${id}/rescan`, { method: "POST" });
}

export function getScanStats() {
  return apiFetch<DashboardStats>("/dashboard");
}

export function compareScans(baselineId: string, currentId: string) {
  const search = new URLSearchParams({
    baseline_id: baselineId,
    current_id: currentId,
  });
  return apiFetch<ScanComparison>(`/scans/compare?${search.toString()}`);
}

export async function downloadScanPdf(id: string): Promise<void> {
  const blob = await apiFetchBlob(`/scans/${id}/report.pdf`);
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `accessbridge-${id}.pdf`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}