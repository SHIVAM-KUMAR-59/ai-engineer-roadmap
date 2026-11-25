/** Typed HTTP contracts and fetch helpers for the Spendwise backend. */

export type Expense = {
  id: string;
  amount_minor: number;
  description: string;
  category: string | null;
  merchant: string | null;
  expense_date: string;
  notes: string | null;
  created_at: string;
  updated_at: string;
};

export type ExpensePage = { items: Expense[]; total: number; page: number; page_size: number };
export type Summary = {
  total_minor: number;
  expense_count: number;
  month_minor: number;
  categories: { category: string; amount_minor: number; count: number }[];
  recent: Expense[];
};
export type Answer = {
  status: "answered" | "cannot_answer";
  answer_value: { amount_minor: number | null; count: number | null; currency: string } | null;
  answer_text: string;
  queries_run: string[];
  steps: string[];
  tokens: number;
  cost: number;
  latency_ms: number;
  supporting_expenses: Pick<Expense, "id" | "amount_minor" | "description" | "category" | "merchant" | "expense_date">[];
  trace_id: string;
};

const API = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

/** Format integer paise as a localized Indian rupee amount. */
export function money(minor: number): string {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(minor / 100);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = body.detail ?? detail;
    } catch {
      // Keep the HTTP status message when the server didn't return JSON.
    }
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

/** Fetch a page of expenses with encoded search/filter parameters. */
export function getExpenses(params: Record<string, string>): Promise<ExpensePage> {
  const search = new URLSearchParams(params);
  return request(`/expenses?${search.toString()}`);
}

/** Fetch actual dashboard aggregates from PostgreSQL. */
export function getSummary(): Promise<Summary> {
  return request("/expenses/summary");
}

/** Create or partially update an expense using integer-paise amounts. */
export function saveExpense(data: Partial<Expense>, id?: string): Promise<Expense> {
  return request(id ? `/expenses/${id}` : "/expenses", {
    method: id ? "PATCH" : "POST",
    body: JSON.stringify(data),
  });
}

/** Delete a selected expense. */
export function deleteExpense(id: string): Promise<void> {
  return request(`/expenses/${id}`, { method: "DELETE" });
}

/** Ask the database-backed natural-language assistant. */
export function askAssistant(question: string): Promise<Answer> {
  return request("/assistant/ask", { method: "POST", body: JSON.stringify({ question }) });
}
