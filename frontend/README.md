# Omni web front end

Next.js 16 (App Router, Server Components) + Tailwind CSS 4 + Lucide icons + outlet-orm + i18next.

- **Sign-in**: `/login` posts to Django `/api/v1/auth/login`; the token is kept in the httpOnly `omni_token` cookie and sent by outlet-orm's `dynamicHeaders` on every request. `src/proxy.ts` sends signed-out visitors to `/login`; a 401 from the API does the same.
- **Languages**: French by default, English available (account menu). Dictionaries in `src/i18n/{fr,en}.json`; `getT()` in Server Components, `useT()` in Client Components. Django receives `Accept-Language` and answers in the same language.
- **Rights**: screens show the actions listed by the API (`allowed_actions`); Django re-checks every call.

## How data flows

```
Browser ──▶ Next.js (Server Components, Server Actions) ──outlet-orm Api models──▶ Django /api/v1 ──▶ PostgreSQL
```

- outlet-orm is used through its **API layer** (`Api` models over HTTP, `queryStrategy: "django"`),
  not its SQL layer: Django stays the only process that reads or writes the database, so
  permissions, entity isolation (RLS) and audit are enforced in one place.
- All outlet-orm code is server-only (`src/lib/api.ts`); the API token never reaches the browser.
- Design tokens from `../design.md` are declared in `src/app/globals.css` (`@theme`).

## Run

```bash
# terminal 1, project root
python manage.py migrate
python manage.py runserver

# terminal 2
cd frontend
cp .env.example .env.local
npm install
npm run dev        # http://localhost:3000
```

## Pages

| Route | Template | outlet-orm call |
|---|---|---|
| `/` | Mail desk KPIs + app switcher | `Mail.where("entity", "=", id).whereIn("status", [...]).paginate(1, 1)` |
| `/mail` | Register: to process / overdue / all, in / out, search | `Mail.where("view", "=", "open")…` (views computed by Django) |
| `/mail/new` | Register mail (or reply with `?reply_to=`) | `Mail.create(data)` → number assigned by Django |
| `/mail/[id]` | Record, status bar, actions allowed by the API, thread, history | `Mail.find(id)`, `mailAction(id, "assign" …)`, `mailHistory(id)` |
| `/mail/[id]/edit` | Correct a mail (A10) | `PATCH /correspondence/mails/{id}` |
| `/login` | Sign in | `POST /auth/login` |
| `/contacts`, `/contacts/new`, `/contacts/[id]` | Cards, form, record with mail history | `Contact.where(...)`, `Contact.create(...)` |
| `/modules` | List | `Module.all()` |
| `/entities` | List with search and pager | `Entity.where("name", "like", q).orderBy("name").paginate(page, 20)` |
| `/entities/[id]` | Record | `Entity.find(id)` |
| `/entities/new` | Form (Server Action) | `Entity.create(data)`, Django 422 errors shown per field |

## Adding a model

1. Expose a Django endpoint returning `{data, total, limit, offset}` for lists.
2. Declare `class X extends Api<XRow> { static endpoint = "/x" }` in `src/lib/api.ts` and call `X.configure(config)`.
3. Do not set `fillable` (see the notes below).

## outlet-orm 15.2.0: points worked around

| Issue | Workaround in this repo |
|---|---|
| `package.json` `exports` has no `types` condition, TypeScript cannot find the types | `paths` entry in `tsconfig.json` |
| API layer is re-exported with `...ApiLayer`; ESM named imports are `undefined` in Next.js, and Turbopack stubs `createRequire(import.meta.url)` | `src/lib/outlet.ts` loads it with Node's `require` via `process.getBuiltinModule` |
| `paginate`: JS is `(page, perPage)`, `.d.ts` says `(perPage, page)` | `paginate()` helper in `src/lib/api.ts` |
| `RetryConfig` type says `retries`, runtime reads `maxRetries` | cast in `src/lib/api.ts` |
| `ApiConfig` type has no `queryStrategy` | cast in `src/lib/api.ts` |
| `getAttribute()` is typed but not implemented | `toJSON()` |
| `fillable` also filters server responses on hydration | `fillable` not used |
| `whereBetween` exists at runtime but not in the `.d.ts` | local cast |
| The `django` strategy has no `<`, `>`, `<=`, `>=`: such conditions are **dropped silently** | use `whereBetween` (→ `__gte` / `__lte`) |

## Next.js 16 note

`useActionState(action.bind(null, id))` made React's server-side signature check loop until
the dev server crashed (`RangeError: Map maximum size exceeded`). Forms pass ids in hidden
fields instead of binding them.

The current entity is kept in the `omni_entity` cookie (entity switcher in the top bar);
Django filters by it on every list request.
