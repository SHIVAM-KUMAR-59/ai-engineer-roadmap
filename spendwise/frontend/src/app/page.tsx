"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { Answer, askAssistant, deleteExpense, Expense, getExpenses, getSummary, money, saveExpense, Summary } from "@/lib/api";

type Draft = { amount: string; description: string; category: string; merchant: string; expense_date: string; notes: string };
const today = () => {
  const date = new Date();
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
};
const blankDraft = (): Draft => ({ amount: "", description: "", category: "Food & drink", merchant: "", expense_date: today(), notes: "" });
const categories = ["Food & drink", "Groceries", "Transport", "Shopping", "Home", "Health", "Travel", "Entertainment", "Other"];

/** Main dashboard, expense manager, and grounded natural-language assistant. */
export default function Home() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [page, setPage] = useState({ items: [] as Expense[], total: 0, page: 1, page_size: 8 });
  const [draft, setDraft] = useState<Draft>(blankDraft());
  const [editing, setEditing] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [asking, setAsking] = useState(false);

  const refresh = useCallback(async (pageNumber: number) => {
    setLoading(true);
    setError("");
    try {
      const [overview, expenses] = await Promise.all([
        getSummary(),
        getExpenses({ page: String(pageNumber), page_size: "8", ...(search ? { search } : {}), ...(category ? { category } : {}) }),
      ]);
      setSummary(overview);
      setPage(expenses);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not load your expenses.");
    } finally {
      setLoading(false);
    }
  }, [category, search]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void refresh(1); }, 0);
    return () => window.clearTimeout(timer);
  }, [refresh]);
  useEffect(() => {
    const poll = window.setInterval(() => {
      void fetch(`${process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api"}/health`).catch(() => undefined);
    }, 60_000);
    return () => window.clearInterval(poll);
  }, []);

  const categoryTotal = useMemo(() => summary?.categories.reduce((total, item) => total + item.amount_minor, 0) ?? 0, [summary]);

  async function onSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const amount = Number(draft.amount);
    if (!Number.isFinite(amount) || amount <= 0) {
      setError("Enter an amount greater than ₹0.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await saveExpense({
        amount_minor: Math.round(amount * 100),
        description: draft.description.trim(),
        category: draft.category || null,
        merchant: draft.merchant.trim() || null,
        expense_date: draft.expense_date,
        notes: draft.notes.trim() || null,
      }, editing ?? undefined);
      setNotice(editing ? "Expense updated." : "Expense added.");
      setDraft(blankDraft());
      setEditing(null);
      await refresh(1);
      window.setTimeout(() => setNotice(""), 3000);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not save this expense.");
    } finally {
      setSaving(false);
    }
  }

  function editExpense(expense: Expense) {
    setEditing(expense.id);
    setDraft({
      amount: (expense.amount_minor / 100).toFixed(2),
      description: expense.description,
      category: expense.category ?? "",
      merchant: expense.merchant ?? "",
      expense_date: expense.expense_date,
      notes: expense.notes ?? "",
    });
    document.getElementById("expense-form")?.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  async function removeExpense(expense: Expense) {
    if (!window.confirm(`Delete “${expense.description}”? This cannot be undone.`)) return;
    try {
      await deleteExpense(expense.id);
      setNotice("Expense deleted.");
      await refresh(page.page);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not delete this expense.");
    }
  }

  async function onAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    setError("");
    try {
      setAnswer(await askAssistant(question.trim()));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The assistant could not answer right now.");
    } finally {
      setAsking(false);
    }
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#top" aria-label="Spendwise home"><span className="brand-mark">s</span><span>spendwise<span className="brand-dot">.</span></span></a>
        <div className="side-label">WORKSPACE</div>
        <a className="nav-link active" href="#overview"><span>◫</span> Overview</a>
        <a className="nav-link" href="#transactions"><span>↗</span> Transactions</a>
        <a className="nav-link" href="#assistant"><span>✳</span> Ask Spendwise <span className="new-tag">AI</span></a>
        <div className="sidebar-bottom">
          <div className="privacy-card"><span className="privacy-icon">◈</span><strong>Your money, your data.</strong><p>Private by design. Your records stay in your database.</p></div>
          <div className="profile"><span className="avatar">S</span><span><strong>My wallet</strong><small>Personal account</small></span><span className="dots">···</span></div>
        </div>
      </aside>

      <section className="content" id="top">
        <header className="topbar"><div><span className="crumb">Workspace</span><span className="crumb-slash">/</span><strong>Overview</strong></div><div className="today-pill"><span className="live-dot" /> Personal workspace</div></header>
        <div className="page-wrap">
          <section className="welcome-row" id="overview">
            <div><div className="eyebrow">YOUR FINANCES, AT A GLANCE</div><h1>A clearer view of <em>your money.</em></h1><p className="subtitle">A little more clarity, every day.</p></div>
            <button className="primary-btn" onClick={() => { setEditing(null); setDraft(blankDraft()); document.getElementById("amount-field")?.focus(); }}><span>＋</span> Add expense</button>
          </section>

          {(error || notice) && <div className={`toast ${error ? "error" : "success"}`} role="status">{error || notice}<button onClick={() => { setError(""); setNotice(""); }} aria-label="Dismiss message">×</button></div>}

          <section className="stats-grid" aria-label="Spending summary">
            <article className="stat-card featured"><div className="stat-top"><span>Total recorded</span><span className="stat-icon green">↗</span></div><strong>{loading && !summary ? "—" : money(summary?.total_minor ?? 0)}</strong><small>Across all your expenses</small><div className="card-orbit orbit-one" /><div className="card-orbit orbit-two" /></article>
            <article className="stat-card"><div className="stat-top"><span>This month</span><span className="stat-icon lavender">▦</span></div><strong>{loading && !summary ? "—" : money(summary?.month_minor ?? 0)}</strong><small>{new Intl.DateTimeFormat("en", { month: "long", year: "numeric" }).format(new Date())}</small></article>
            <article className="stat-card"><div className="stat-top"><span>Transactions</span><span className="stat-icon peach">⌁</span></div><strong>{loading && !summary ? "—" : summary?.expense_count ?? 0}</strong><small>Expenses recorded</small></article>
            <article className="stat-card"><div className="stat-top"><span>Top category</span><span className="stat-icon blue">◉</span></div><strong className="top-category">{summary?.categories[0]?.category ?? "—"}</strong><small>{summary?.categories[0] ? `${money(summary.categories[0].amount_minor)} spent` : "Add an expense to begin"}</small></article>
          </section>

          <div className="dashboard-grid">
            <section className="panel transactions-panel" id="transactions">
              <div className="panel-heading"><div><div className="eyebrow">YOUR ACTIVITY</div><h2>Recent transactions</h2></div><button className="text-button" onClick={() => document.getElementById("expense-list")?.scrollIntoView({ behavior: "smooth" })}>View all <span>→</span></button></div>
              <div className="filters"><label className="search-box"><span>⌕</span><input aria-label="Search expenses" placeholder="Search expenses..." value={search} onChange={(event) => setSearch(event.target.value)} /></label><select aria-label="Filter category" value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option>{categories.map((item) => <option key={item}>{item}</option>)}</select></div>
              <div className="table-wrap" id="expense-list">
                <table><thead><tr><th>DESCRIPTION</th><th>CATEGORY</th><th>DATE</th><th className="amount-col">AMOUNT</th><th><span className="sr-only">Actions</span></th></tr></thead>
                  <tbody>{page.items.map((expense, index) => <tr key={expense.id}><td><div className="expense-name"><span className={`merchant-icon icon-${index % 5}`}>{(expense.merchant ?? expense.description).slice(0, 1).toUpperCase()}</span><span><strong>{expense.description}</strong><small>{expense.merchant ?? "—"}</small></span></div></td><td><span className="category-pill">{expense.category ?? "Uncategorized"}</span></td><td className="date-cell">{new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" }).format(new Date(`${expense.expense_date}T12:00:00`))}</td><td className="amount-col"><strong>{money(expense.amount_minor)}</strong></td><td><div className="row-actions"><button onClick={() => editExpense(expense)} aria-label={`Edit ${expense.description}`}>Edit</button><button onClick={() => void removeExpense(expense)} aria-label={`Delete ${expense.description}`}>Delete</button></div></td></tr>)}</tbody>
                </table>
                {!loading && page.items.length === 0 && <div className="empty-state"><span>◌</span><strong>{search || category ? "No matching expenses" : "Your story starts here"}</strong><p>{search || category ? "Try changing your search or filter." : "Add your first expense to see it here."}</p></div>}
                {loading && <div className="loading-state">Loading your expenses…</div>}
              </div>
              <div className="pagination"><span>Showing <strong>{page.items.length ? (page.page - 1) * page.page_size + 1 : 0}–{(page.page - 1) * page.page_size + page.items.length}</strong> of {page.total}</span><div><button disabled={page.page <= 1} onClick={() => void refresh(page.page - 1)} aria-label="Previous page">←</button><button disabled={page.page * page.page_size >= page.total} onClick={() => void refresh(page.page + 1)} aria-label="Next page">→</button></div></div>
            </section>

            <div className="right-column">
              <section className="panel category-panel"><div className="panel-heading"><div><div className="eyebrow">WHERE IT GOES</div><h2>By category</h2></div><span className="panel-menu">···</span></div>
                {summary?.categories.length ? <><div className="category-total"><strong>{money(categoryTotal)}</strong><span>total</span></div><div className="category-bars">{summary.categories.slice(0, 5).map((item, index) => <div className="bar-row" key={item.category}><div className="bar-label"><span><i className={`bar-dot bar-${index}`} />{item.category}</span><strong>{money(item.amount_minor)}</strong></div><div className="bar-track"><span className={`bar-fill fill-${index}`} style={{ width: `${Math.max(3, (item.amount_minor / categoryTotal) * 100)}%` }} /></div></div>)}</div></> : <div className="mini-empty">Category totals will appear when you add expenses.</div>}
                <div className="category-foot"><span>Based on all recorded expenses</span><span>↗</span></div>
              </section>

              <section className="assistant-card" id="assistant"><div className="assistant-top"><span className="sparkle">✳</span><span className="powered">SPENDWISE AI</span><span className="assistant-badge">BETA</span></div><h2>Curious about your spending?</h2><p>Ask a question. Get a clear answer grounded in your transactions.</p>
                <form className="ask-form" onSubmit={onAsk}><label className="sr-only" htmlFor="ask-question">Ask about your spending</label><input id="ask-question" placeholder="e.g. What did I spend on food?" value={question} onChange={(event) => setQuestion(event.target.value)} /><button disabled={asking || !question.trim()} aria-label="Send question">{asking ? "…" : "↑"}</button></form>
                <div className="suggestions"><button onClick={() => setQuestion("How much did I spend this month?")}>This month ↗</button><button onClick={() => setQuestion("What were my five largest expenses?")}>Top expenses ↗</button></div>
                {answer && <div className={`answer-box ${answer.status === "cannot_answer" ? "cannot-answer" : ""}`} aria-live="polite"><div className="answer-label">{answer.status === "answered" ? "YOUR ANSWER" : "A QUICK NOTE"}</div><p>{answer.answer_text}</p>{answer.answer_value?.amount_minor !== null && answer.answer_value?.amount_minor !== undefined && <strong className="answer-value">{money(answer.answer_value.amount_minor)}</strong>}{answer.supporting_expenses.length > 0 && <div className="evidence-list"><span>BASED ON {answer.supporting_expenses.length} RECORDS</span>{answer.supporting_expenses.slice(0, 4).map((item) => <div key={item.id}><span>{item.description}</span><strong>{money(item.amount_minor)}</strong></div>)}</div>}</div>}
              </section>
            </div>
          </div>

          <section className="panel add-panel" id="expense-form"><div className="panel-heading"><div><div className="eyebrow">KEEP IT UP TO DATE</div><h2>{editing ? "Edit expense" : "Add an expense"}</h2></div>{editing && <button className="text-button" onClick={() => { setEditing(null); setDraft(blankDraft()); }}>Cancel edit</button>}</div>
            <form onSubmit={onSave} className="expense-form"><label>Amount <span>₹</span><div className="amount-input"><span>₹</span><input id="amount-field" type="number" inputMode="decimal" step="0.01" min="0.01" placeholder="0.00" value={draft.amount} onChange={(event) => setDraft({ ...draft, amount: event.target.value })} required /></div></label><label>Description<input placeholder="What was it for?" value={draft.description} onChange={(event) => setDraft({ ...draft, description: event.target.value })} maxLength={10000} required /></label><label>Category<select value={draft.category} onChange={(event) => setDraft({ ...draft, category: event.target.value })}><option value="">Choose category</option>{categories.map((item) => <option key={item}>{item}</option>)}</select></label><label>Merchant<input placeholder="Optional" value={draft.merchant} onChange={(event) => setDraft({ ...draft, merchant: event.target.value })} maxLength={255} /></label><label>Date<input type="date" value={draft.expense_date} onChange={(event) => setDraft({ ...draft, expense_date: event.target.value })} required /></label><label className="form-notes">Notes <span>OPTIONAL</span><input placeholder="Add a note for later" value={draft.notes} onChange={(event) => setDraft({ ...draft, notes: event.target.value })} maxLength={10000} /></label><div className="form-submit"><span>Amounts are stored securely as paise.</span><button className="primary-btn" disabled={saving}>{saving ? "Saving…" : editing ? "Save changes" : "Save expense"}</button></div></form>
          </section>

          <footer className="footer"><span>Spendwise <span className="brand-dot">·</span> A little more clarity.</span><span>Private by design <span className="footer-lock">◈</span></span></footer>
        </div>
      </section>
    </main>
  );
}
