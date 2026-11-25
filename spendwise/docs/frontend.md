# Frontend

The Next.js application is in `frontend/`; its API contract and fetch helpers are in `src/lib/api.ts`, while `src/app/page.tsx` composes the dashboard, expense list/forms, and assistant panel.

## User flows

- Summary totals/category bars come from `GET /api/expenses/summary`.
- Search/category filters and pagination call the real expense list endpoint.
- The create/edit form converts a decimal rupee entry to integer paise before POST/PATCH.
- Delete requires browser confirmation and reports API failures.
- The assistant displays the validated answer, structured value, and up to 20 support records.
- Initial loading, empty results, errors, save success, and delete success have visible states.

Set `NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local`; default is `http://localhost:8000/api`. Backend `CORS_ORIGINS` must include the site origin, default `http://localhost:3000`.

Commands from `frontend/`:

```bash
npm ci
npm run dev
npm run lint
npm run typecheck
npm run build
```

The layout adapts to narrow screens; forms use labels, controls expose accessible names, and date rendering avoids timezone shifts by parsing dates at local midday.
