export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Organization = {
  id: string;
  name: string;
  slug: string;
  created_at: string;
};

export type Contract = {
  id: string;
  organization_id: string;
  created_by_id: string;
  title: string;
  status: "draft" | "uploading" | "processing" | "ready" | "failed" | "deleted";
  created_at: string;
  updated_at: string;
};

export type Document = {
  id: string;
  organization_id: string;
  contract_id: string;
  uploaded_by_id: string;
  original_filename: string;
  content_type: string;
  byte_size: number;
  sha256: string;
  page_count: number | null;
  status: "uploaded" | "extracted" | "processing" | "failed" | "deleted";
  created_at: string;
};

export type Analysis = {
  id: string;
  organization_id: string;
  contract_id: string;
  status: "queued" | "processing" | "completed" | "failed" | "inconclusive";
  disclaimer: string;
  prompt_version: string;
  created_at: string;
};

export type LegalReference = {
  norm_identifier: string;
  title: string;
  canonical_url: string;
};

export type AnalysisFinding = {
  id: string;
  clause_id: string;
  page_number: number;
  clause_text: string;
  category: string;
  description: string;
  risk_level: "low" | "moderate" | "high" | "critical";
  status: "identified" | "indication" | "inconclusive" | "human_review_required";
  confidence: number;
  review_required: boolean;
  suggestion: string;
  legal_references: LegalReference[];
};

export type AnalysisReport = {
  analysis: Analysis;
  findings: AnalysisFinding[];
};

export type ProcessingJob = {
  id: string;
  organization_id: string;
  analysis_id: string | null;
  task_name: string;
  status: "queued" | "running" | "completed" | "failed" | "retry" | "cancelled";
  attempts: number;
  max_attempts: number;
  last_error: string | null;
  created_at: string;
  updated_at: string;
};

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("access_token");
}

export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem("access_token", token);
  else window.localStorage.removeItem("access_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const isFormBody =
    options.body instanceof FormData || options.body instanceof URLSearchParams;
  if (!isFormBody && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (options.body instanceof URLSearchParams && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/x-www-form-urlencoded");
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    let message = `Erro ${response.status}`;
    try {
      const body = await response.json();
      message = body.detail ?? message;
    } catch {}
    throw new Error(typeof message === "string" ? message : JSON.stringify(message));
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  register: (email: string, password: string) =>
    request<{ id: string; email: string }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  login: async (email: string, password: string) => {
    const body = new URLSearchParams({ username: email, password });
    const response = await request<{ access_token: string }>("/api/v1/auth/login", {
      method: "POST",
      body,
    });
    setToken(response.access_token);
    return response;
  },
  logout: () => setToken(null),
  me: () => request<{ id: string; email: string }>('/api/v1/users/me'),
  organizations: () => request<Organization[]>("/api/v1/organizations"),
  createOrganization: (name: string, slug: string) =>
    request<Organization>("/api/v1/organizations", {
      method: "POST",
      body: JSON.stringify({ name, slug }),
    }),
  contracts: (organizationId: string) =>
    request<Contract[]>(`/api/v1/organizations/${organizationId}/contracts`),
  createContract: (organizationId: string, title: string) =>
    request<Contract>(`/api/v1/organizations/${organizationId}/contracts`, {
      method: "POST",
      body: JSON.stringify({ title }),
    }),
  updateContract: (organizationId: string, contractId: string, title: string) =>
    request<Contract>(
      `/api/v1/organizations/${organizationId}/contracts/${contractId}`,
      {
        method: "PATCH",
        body: JSON.stringify({ title }),
      },
    ),
  deleteContract: (organizationId: string, contractId: string) =>
    request<void>(
      `/api/v1/organizations/${organizationId}/contracts/${contractId}`,
      { method: "DELETE" },
    ),
  uploadDocument: async (organizationId: string, contractId: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Document>(
      `/api/v1/organizations/${organizationId}/contracts/${contractId}/documents`,
      { method: "POST", body: form },
    );
  },
  documents: (organizationId: string, contractId: string) =>
    request<Document[]>(`/api/v1/organizations/${organizationId}/contracts/${contractId}/documents`),
  extractDocument: (organizationId: string, contractId: string, documentId: string) =>
    request<unknown[]>(`/api/v1/organizations/${organizationId}/contracts/${contractId}/documents/${documentId}/extract`, { method: "POST" }),
  deleteDocument: (organizationId: string, contractId: string, documentId: string) =>
    request<void>(
      `/api/v1/organizations/${organizationId}/contracts/${contractId}/documents/${documentId}`,
      { method: "DELETE" },
    ),
  createAnalysis: (organizationId: string, contractId: string) =>
    request<Analysis>(`/api/v1/organizations/${organizationId}/contracts/${contractId}/analyses`, { method: "POST" }),
  getAnalysis: (organizationId: string, contractId: string, analysisId: string) =>
    request<Analysis>(`/api/v1/organizations/${organizationId}/contracts/${contractId}/analyses/${analysisId}`),
  getReport: (organizationId: string, contractId: string, analysisId: string) =>
    request<AnalysisReport>(`/api/v1/organizations/${organizationId}/contracts/${contractId}/analyses/${analysisId}/report`),
  jobs: (organizationId: string, contractId: string, analysisId: string) =>
    request<ProcessingJob[]>(`/api/v1/organizations/${organizationId}/contracts/${contractId}/analyses/${analysisId}/jobs`),
  async downloadDocument(organizationId: string, contractId: string, documentId: string) {
    const token = getToken();
    const response = await fetch(
      `${API_URL}/api/v1/organizations/${organizationId}/contracts/${contractId}/documents/${documentId}/content`,
      { headers: token ? { Authorization: `Bearer ${token}` } : {} },
    );
    if (!response.ok) throw new Error("Não foi possível abrir o PDF.");
    return response.blob();
  },
};
