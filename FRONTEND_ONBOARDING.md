# Frontend Onboarding: Galaxium Travels

Audience: an experienced Angular developer joining the frontend. Everything below was checked against the code in `booking_system_frontend/`. Line numbers are accurate at the time of writing.

---

## 1. The 60-second picture

Galaxium Travels is a demo interplanetary flight-booking site. The frontend is a **React 19 + TypeScript + Vite + Tailwind** single-page app. It never talks to the Java hold service directly. It only talks to the Python/FastAPI backend, which proxies quote and hold calls to Java.

```mermaid
flowchart LR
    Browser["React SPA<br/>:5173"] -->|"/api/* (Vite proxy strips /api)"| Py["Python FastAPI<br/>:8001"]
    Py -->|"REST: flights, users, bookings"| DB[(SQLite / Postgres)]
    Py -->|"proxy: /quotes, /holds"| Java["Java hold service<br/>Spring Boot :8080"]
    Java -->|"on confirm: /internal/bookings/from-hold"| Py
```

Run it locally:

```bash
./start.sh                                   # everything (needs Java 17 or 21 for the hold service)
# or just the frontend:
cd booking_system_frontend && npm install && npm run dev   # http://localhost:5173
```

The frontend alone is enough for browsing. Flights come from the Python backend on `:8001`. **Quotes and holds fail with a toast if the Java service isn't running.**

---

## 2. Angular to React cheat sheet (as used in *this* repo)

| Angular | Here | Where to look |
|---|---|---|
| `main.ts` + `bootstrapApplication` / `AppModule` | `ReactDOM.createRoot(...).render(<App/>)` | [`main.tsx`](booking_system_frontend/src/main.tsx) |
| `NgModule` | None. A file imports what it uses. | n/a |
| `RouterModule.forRoot(routes)` + `<router-outlet>` | `<BrowserRouter><Routes><Route .../></Routes>` | [`App.tsx`](booking_system_frontend/src/App.tsx) |
| `ActivatedRoute.params` | `useParams()`, `useSearchParams()` | [`DestinationDetail.tsx`](booking_system_frontend/src/pages/DestinationDetail.tsx), [`Flights.tsx`](booking_system_frontend/src/pages/Flights.tsx:17) |
| Route guard (`canActivate`) | An `if (!user) navigate(...)` inside a `useEffect`. There are **no guards**. | [`MyBookings.tsx`](booking_system_frontend/src/pages/MyBookings.tsx:83) |
| `@Component` + template | Function returning JSX | `pages/`, `components/` |
| `@Input()` / `@Output()` | Props object, with callbacks like `onClose`, `onSuccess` | e.g. [`BookingModal.tsx`](booking_system_frontend/src/components/bookings/BookingModal.tsx:24) |
| `*ngIf` / `*ngFor` | `{cond && <X/>}` / `{items.map(i => <X key=.../>)}` | everywhere |
| Component property + change detection | `useState`; a state change re-renders the function | everywhere |
| `ngOnInit`, `ngOnDestroy` | `useEffect(() => { ...; return cleanup }, [deps])` | [`Flights.tsx`](booking_system_frontend/src/pages/Flights.tsx:60) |
| Getter / `computed()` | `useMemo` (or just compute inline) | [`Home.tsx`](booking_system_frontend/src/pages/Home.tsx:64) |
| `@Injectable` service + DI | Plain exported functions (`api.ts`) and React Context | [`api.ts`](booking_system_frontend/src/services/api.ts), [`useUser.tsx`](booking_system_frontend/src/hooks/useUser.tsx) |
| `HttpClient` + `HttpInterceptor` | One `axios` instance with a response interceptor | [`api.ts`](booking_system_frontend/src/services/api.ts:14) |
| RxJS `Observable` / `async` pipe | `Promise` + `async/await` inside effects or handlers. **No RxJS.** | [`MyBookings.tsx`](booking_system_frontend/src/pages/MyBookings.tsx:24) |
| NgRx / signals store | None. Local `useState` plus one Context (`UserProvider`) plus `localStorage`. | [`useUser.tsx`](booking_system_frontend/src/hooks/useUser.tsx) |
| Reactive forms | Controlled inputs (`value` + `onChange` + `useState`), manual validation | [`UserIdentification.tsx`](booking_system_frontend/src/components/user/UserIdentification.tsx) |
| Pipes (`date`, `currency`) | Plain functions | [`utils/formatters.ts`](booking_system_frontend/src/utils/formatters.ts) |
| `ng-content` / content projection | `children` prop | [`Layout.tsx`](booking_system_frontend/src/components/layout/Layout.tsx), [`Modal.tsx`](booking_system_frontend/src/components/common/Modal.tsx) |
| Lazy-loaded module | `React.lazy(() => import(...))` + `<Suspense>` | [`Home.tsx`](booking_system_frontend/src/pages/Home.tsx:22) |
| `ErrorHandler` | A class-based `ErrorBoundary` | [`MapErrorBoundary.tsx`](booking_system_frontend/src/components/solar/MapErrorBoundary.tsx) |
| `ng test` (Karma/Jest) | Vitest (`npm test`), Jest-compatible API | [`solar/*.test.ts`](booking_system_frontend/src/solar) |
| Component SCSS / Material | Tailwind utility classes in `className` | [`tailwind.config.js`](booking_system_frontend/tailwind.config.js), [`index.css`](booking_system_frontend/src/index.css) |

**Mental-model shifts that matter most:**

1. **A component is a function that re-runs on every state change.** There is no instance and no `this`. Anything you want to keep between renders lives in `useState`, `useRef` or outside the component.
2. **The `useEffect` dependency array is your subscription list.** An empty `[]` runs once on mount. A missing dependency gives stale-closure bugs. ESLint's `react-hooks` plugin enforces this, so listen to it.
3. **State is immutable.** Call `setX(newValue)` and never mutate. There is no zone.js that notices mutation.
4. **`key` on list items is mandatory**, much like `trackBy`.
5. **Hooks must be called unconditionally and in the same order**, so never inside `if` or loops. In [`BookingModal.tsx`](booking_system_frontend/src/components/bookings/BookingModal.tsx:52), `if (!flight) return null` comes *after* all the hooks for exactly this reason.

---

## 3. Directory map

```
booking_system_frontend/
├── index.html                  HTML shell (Vite entry)
├── vite.config.ts              dev server :5173, /api proxy -> :8001, vendor chunk
├── tailwind.config.js          custom space palette + fonts + animations
├── eslint.config.js            flat ESLint config (typescript-eslint, react-hooks)
├── Dockerfile / nginx.conf     prod: build, then nginx serves SPA and proxies /api
└── src/
    ├── main.tsx                bootstrap
    ├── App.tsx                 providers + routes
    ├── index.css               Tailwind layers + shared classes (.panel, .eyebrow, .btn-*)
    ├── pages/                  one component per route (4 pages)
    ├── components/
    │   ├── layout/             Layout, Header, Footer
    │   ├── common/             Button, Modal, Input, Card, PlanetOrb, Starfield, LoadingSpinner
    │   ├── flights/            FlightBoard, FlightFilters
    │   ├── bookings/           BookingModal, BookingCard, HoldCard, HoldRing
    │   ├── user/               UserIdentification (sign-in / register modal)
    │   └── solar/              3D solar-system map (three.js / react-three-fiber)
    ├── solar/                  pure logic for the map (orbits, sim clock, textures) + the only tests
    ├── services/api.ts         ALL HTTP calls
    ├── hooks/                  useUser (Context provider), useUserContext, useCountdown
    ├── utils/                  formatters, holdStorage (localStorage), seatClasses
    ├── data/destinations.ts    static content for the 7 destination pages
    └── types/index.ts          shared TS interfaces
```

---

## 4. App shell: what wraps every page

[`App.tsx`](booking_system_frontend/src/App.tsx) is the whole "module":

```tsx
<BrowserRouter>
  <UserProvider>          // global "who is logged in" (Context)
    <Layout>              // starfield bg + Toaster + Header + <main> + Footer
      <Routes> ... </Routes>
    </Layout>
  </UserProvider>
</BrowserRouter>
```

| URL | Page component | What the user sees |
|---|---|---|
| `/` | [`Home`](booking_system_frontend/src/pages/Home.tsx) | Full-screen 3D solar system hero, 4 stat tiles, 7 destination cards, "next departure" |
| `/flights` | [`Flights`](booking_system_frontend/src/pages/Flights.tsx) | Search and filters plus an expandable departure board |
| `/bookings` | [`MyBookings`](booking_system_frontend/src/pages/MyBookings.tsx) | Active holds (with countdown rings), bookings as boarding passes, past bookings |
| `/destinations/:slug` | [`DestinationDetail`](booking_system_frontend/src/pages/DestinationDetail.tsx) | Facts, hazards, gallery and upcoming flights for one world |
| `*` | `Home` | Unknown URLs silently render Home. There is no 404 page. |

[`Layout.tsx`](booking_system_frontend/src/components/layout/Layout.tsx) is where the `react-hot-toast` `<Toaster>` is mounted, so every `toast.error(...)` in the app lands in the top-right corner.

[`Header.tsx`](booking_system_frontend/src/components/layout/Header.tsx) is the fixed navbar. "My Bookings" only appears when `user` is set (line 17). The right-hand button depends on state. A logged-in user gets Logout. On `/` a visitor gets "Book a Flight", which links to `/flights`. Everywhere else a visitor gets Login, which opens the `UserIdentification` modal.

---

## 5. "Auth": there isn't any (deliberately)

- Identity is just `{ user_id, name, email }` stored in `localStorage` under `galaxium_user` ([`useUser.tsx`](booking_system_frontend/src/hooks/useUser.tsx:6)).
- No password, token, cookie or session. Sign-in means "look up a user by name and email" (`GET /user`).
- `UserProvider` initialises state lazily from `localStorage`. Components read it via `const { user, setUser, logout } = useUser()` from [`useUserContext.ts`](booking_system_frontend/src/hooks/useUserContext.ts). This is the React equivalent of injecting an `AuthService`.
- The backend also checks `name` against `user_id` when booking. That is an intentional security quirk, noted in `AGENTS.md`.

The sign-in UI lives in [`UserIdentification.tsx`](booking_system_frontend/src/components/user/UserIdentification.tsx). Any "Book" action while logged out opens this modal first, then continues into the booking modal.

---

## 6. The API layer ([`services/api.ts`](booking_system_frontend/src/services/api.ts))

One axios instance: `baseURL = import.meta.env.VITE_API_URL || '/api'`.

- **Dev:** the base is `/api`. Vite's proxy ([`vite.config.ts`](booking_system_frontend/vite.config.ts)) rewrites `/api/flights` to `http://localhost:8001/flights`.
- **Prod (Docker):** nginx does the same job using `nginx.conf`.
- `VITE_API_URL` overrides this (see `.env.example`).

| Function | HTTP | Goes to | Used by |
|---|---|---|---|
| `getFlights(filters?)` | `GET /flights?...` | Python | Home, Flights, MyBookings, DestinationDetail |
| `registerUser(data)` | `POST /register` | Python | UserIdentification |
| `getUserByCredentials(name, email)` | `GET /user` | Python | UserIdentification |
| `bookFlight(data)` | `POST /book` | Python | Not used by the current UI. The UI books via holds. |
| `getUserBookings(userId)` | `GET /bookings/{id}` | Python | MyBookings |
| `cancelBooking(id)` | `POST /cancel/{id}` | Python | MyBookings |
| `createQuote(data)` | `POST /quotes` | Python then **Java** | BookingModal |
| `getQuote(id)` | `GET /quotes/{id}` | Python then **Java** | Not used by the UI |
| `createHold(quoteId)` | `POST /quotes/{id}/holds` | Python then **Java** | BookingModal |
| `getHold(id)` | `GET /holds/{id}` | Python then **Java** | MyBookings |
| `confirmHold(id)` | `POST /holds/{id}/confirm` | Python then **Java**, which calls back to Python | BookingModal, HoldCard |
| `releaseHold(id)` | `POST /holds/{id}/release` | Python then **Java** | BookingModal, HoldCard |

Types for all of the above are in [`types/index.ts`](booking_system_frontend/src/types/index.ts). Note the casing split: the Python endpoints use `snake_case` (`flight_id`) and the Java-proxied ones use `camelCase` (`quoteId`, `reservedUntil`).

### Error handling: read this section carefully

Two non-obvious things, both called out in `AGENTS.md`:

1. **Python errors.** Don't trust HTTP status alone. The interceptor ([`api.ts:22`](booking_system_frontend/src/services/api.ts:22)) rejects with `error.response.data` when the backend replies with an error status, or with a synthetic `NETWORK_ERROR` object otherwise. Callers narrow results with the `isErrorResponse()` type guard (`success === false`) and catch rejections in `try/catch`.
2. **Java proxy errors come back as HTTP 200** with body `{"error": "..."}` ([`server.py`](booking_system_backend/server.py:254) swallows `httpx.HTTPError`). Axios does not reject these, so every quote and hold function calls `assertNotProxyError()` ([`api.ts:161`](booking_system_frontend/src/services/api.ts:161)) to throw manually. **If you add a new proxied call, you must do the same.**

> **Likely bug worth verifying (I read the code but did not run it):** the backend raises `HTTPException(status_code=..., detail=result.model_dump())` ([`server.py:165`](booking_system_backend/server.py:165) and similar), and there is no custom exception handler. FastAPI wraps that as `{"detail": {"success": false, "error": ..., ...}}`. The interceptor rejects with that wrapper, but the catch blocks read `error.details || error.error` at the top level. That would give `undefined`, so users would see the generic fallback text ("An error occurred", "Failed to cancel booking"). The "User not found, switch to Register" branch in `UserIdentification` (`isErrorResponse(result)`) would also never fire for a 404, because a 404 rejects and goes to `catch`. Try signing in with an unknown user and watch the Network tab to confirm.

---

## 7. Page-by-page: code to screen

### Home (`/`): [`Home.tsx`](booking_system_frontend/src/pages/Home.tsx)

- **Hero:** a three.js solar system (`components/solar/SolarSystemMap`), loaded with `React.lazy` so the text paints first.
  - Behind `MapErrorBoundary`, and gated on [`isWebGLAvailable`](booking_system_frontend/src/solar/webgl.ts). If WebGL is missing or the scene throws, you get text over the starfield.
  - Clicking a ship or planet opens `FlightPanel` or `BodyPanel`, and "Book" from there starts the booking flow.
  - The orbital maths (`solar/orbits.ts`, `solar/flights.ts`, `solar/simClock.ts`) is pure TypeScript and is what the Vitest tests cover.
- `getFlights()` is called once on mount. Failures are only `console.warn`'d because the hero works without flights.
- Stats, the "next departure" card and per-destination "from X credits" are all derived from the live flight list with `useMemo`/helpers.
- Destination cards come from static data in [`data/destinations.ts`](booking_system_frontend/src/data/destinations.ts) and link to `/destinations/:slug`.
- `useSyncExternalStore` is used to subscribe to a media query, which gives a responsive layout shift of the sun. It is the React way to bind to a browser event source.

### Flights (`/flights`): [`Flights.tsx`](booking_system_frontend/src/pages/Flights.tsx)

- State: `filters` (server-side, sent to `/flights`), `searchTerm` (**client-side** substring match on origin or destination, lines 93 to 99), `selectedFlight`, `selectedClass`, and two modal flags.
- `loadFlights` is a `useCallback` keyed on `filters`, and a `useEffect` re-fetches when it changes. This is the idiom equivalent of `valueChanges.pipe(switchMap(...))`.
- Retries up to 3 times with growing delays and a toast on each retry. After the final failure it shows a "Schedule unavailable / Try again" panel.
- `?destination=Mars` in the URL pre-fills the search box. `DestinationDetail` links here.
- UI is split into [`FlightFilters`](booking_system_frontend/src/components/flights/FlightFilters.tsx) (inputs) and [`FlightBoard`](booking_system_frontend/src/components/flights/FlightBoard.tsx) (rows that expand into 3 cabin cards: economy, business, galaxium). Both are "dumb": they take props and emit callbacks.
- Click "Book" on a cabin and `handleBookFlight` runs. A logged-out user gets `UserIdentification` first. A logged-in user goes straight to `BookingModal`.

### My Bookings (`/bookings`): [`MyBookings.tsx`](booking_system_frontend/src/pages/MyBookings.tsx)

- Redirects to `/flights` if there is no user (line 83).
- Loads bookings and flights in parallel (`Promise.all`, like `forkJoin`), then reconciles holds (see section 8).
- Splits bookings into active (`status === 'booked'`) and past. Cancel opens a confirmation `Modal`, then calls `cancelBooking`.
- Renders `HoldCard`, `BookingCard` (boarding-pass style) and an empty state.

### Destination detail (`/destinations/:slug`): [`DestinationDetail.tsx`](booking_system_frontend/src/pages/DestinationDetail.tsx)

- `useParams()` gives the slug. Facts, hazards and gallery are static. Only "flights departing soon" calls the API (`getFlights({ destination })`).

---

## 8. The booking flow end to end (the one thing you must understand)

Users never "book" directly. They **quote, hold, then confirm**. The UI is one modal, [`BookingModal.tsx`](booking_system_frontend/src/components/bookings/BookingModal.tsx), driven by `step: 'select' | 'quote' | 'hold'`.

```mermaid
sequenceDiagram
    actor U as User
    participant F as BookingModal
    participant P as Python (proxy)
    participant J as Java hold service
    U->>F: pick cabin, "Get quote"
    F->>P: POST /quotes
    P->>J: POST /api/v1/quotes
    J-->>F: Quote (price of record)
    U->>F: "Place hold"
    F->>P: POST /quotes/{id}/holds
    P->>J: create hold (15 min)
    J-->>F: Hold { holdId, reservedUntil }
    F->>F: storeHold() in localStorage, start countdown
    alt user confirms in time
        U->>F: "Confirm booking"
        F->>P: POST /holds/{id}/confirm
        P->>J: confirm
        J->>P: POST /internal/bookings/from-hold
        P-->>J: real Booking created
        J-->>F: Hold { status: CONFIRMED, externalBookingReference }
    else user releases or lets it expire
        F->>P: POST /holds/{id}/release (or the scheduler expires it)
    end
```

Details that matter:

- **Price of record** is `quote.totalPrice` once a quote exists, not the price shown on the flight card ([line 59](booking_system_frontend/src/components/bookings/BookingModal.tsx:59)).
- **Quote validity is 24 hours** (UI text, line 253). **The hold is 15 minutes.** `HOLD_DURATION_MS` in [`HoldRing.tsx`](booking_system_frontend/src/components/bookings/HoldRing.tsx:5) hard-codes 15 minutes and mirrors `hold.duration.minutes` in the Java `application.properties`. If one changes, the other must change too.
- **Countdown:** [`useCountdown(reservedUntil)`](booking_system_frontend/src/hooks/useCountdown.ts) re-renders every second and returns ms left (0 once expired). It drives `HoldRing` and the `isExpired` flag.
- **Holds survive a page refresh via `localStorage`**, key `galaxium_holds_{userId}` ([`utils/holdStorage.ts`](booking_system_frontend/src/utils/holdStorage.ts)). Closing the modal does *not* release the hold. The footer says "Find it in My Bookings".
- **MyBookings reconciles** each stored hold against `GET /holds/{id}`. It keeps it only if `status === 'HELD'` and it isn't locally expired. If the API call fails, it falls back to the local expiry check ([`MyBookings.tsx:24`](booking_system_frontend/src/pages/MyBookings.tsx:24)). [`HoldCard`](booking_system_frontend/src/components/bookings/HoldCard.tsx) offers Confirm and Release from there.
- **Error handling in `BookingModal` is coarse:** each handler does `catch { toast.error('Failed to ...') }` and ignores the error content. `handleGetQuote` assumes the Java service is down ("Make sure the inventory service is running").
- **Seat counts are not refreshed inside the modal.** The parent reloads flights via `onSuccess` after a confirmed booking.

---

## 9. Shared building blocks

- **Common components** ([`components/common/`](booking_system_frontend/src/components/common)) are barrel-exported from `index.ts`: `import { Modal, Button, PlanetOrb } from '../common'`. `Modal` animates with framer-motion and is used for sign-in, booking and cancel confirmation.
- **Notifications:** `import toast from 'react-hot-toast'`. It is a global function, not an injected service.
- **Icons:** `lucide-react`. **Class merging:** `clsx`. **Dates:** `date-fns`, wrapped in `utils/formatters.ts`.
  - `formatters.ts` has a workaround that strips a duplicated `Z` from backend timestamps such as `+00:00Z`. Keep it if you touch date parsing.
- **Seat classes:** [`utils/seatClasses.ts`](booking_system_frontend/src/utils/seatClasses.ts) is the single source for labels, features and availability colours across the board, modal and cards.
- **Styling:**
  - Colours are **custom tokens**: `space-dark`, `star-white`, `cosmic-purple`, `nebula-pink`, `alien-green`, `solar-orange`. Do not assume stock Tailwind names such as `blue-500`.
  - Reusable classes are defined in `index.css` under `@layer components`: `.panel`, `.glass-card`, `.eyebrow`, `.btn-primary`, `.btn-secondary`, `.btn-danger`, `.text-link`, `.input-field`. Prefer these over repeating long utility strings.
  - Fonts are Space Grotesk (sans) and JetBrains Mono (numbers, IDs).

---

## 10. Tooling, checks and gotchas

| Task | Command (in `booking_system_frontend/`) |
|---|---|
| Dev server | `npm run dev` |
| Type-check + build | `npm run build` (`tsc -b && vite build`) |
| Lint | `npm run lint` |
| Unit tests | `npm test` (Vitest, `src/solar/*.test.ts` only) |

- **Automated checks run after every edit** (lifecycle hooks in [`.bob/settings.json`](.bob/settings.json)). Editing a `.ts` or `.tsx` file runs `tsc -b` and eslint. If a tool call is blocked, read `.bob/hooks/state/.last-block`. The `verify` skill is the supported way to validate changes.
- `tsconfig` is `strict` with `noUnusedLocals` and `noUnusedParameters`. Unused imports fail the build.
- **Don't edit `dist/`.** It is build output.
- **Test coverage is thin:** only the 3D-map maths is unit-tested. There are no component or page tests. Cross-service behaviour is covered by the Python e2e suite in `e2e/` (needs Docker).
- `FlightFilters` in `api.ts` mixes two naming styles (`sort`/`order` and `sort_by`/`sort_order`) left over from merged branches. Check which one the backend honours before adding a filter.
- `bookFlight` and `getQuote` exist but are not called by any component.
- The catch-all route renders Home, so mistyped URLs look like valid pages.
- Docker needs Colima on macOS (see `AGENTS.md` Prerequisites). The Java hold service needs JDK 17 or 21, not 22+.

---

## 11. Suggested first-week path

1. Run `./start.sh` (or the frontend plus backend) and click through the whole flow: Home, Flights, Login, Book, Hold, Confirm, My Bookings, Cancel.
2. Read in this order: `App.tsx`, `Layout.tsx`, `hooks/useUser.tsx`, `services/api.ts`, `pages/Flights.tsx`, `components/bookings/BookingModal.tsx`, `pages/MyBookings.tsx`.
3. Keep browser DevTools open on the **Network** and **Application → Local Storage** tabs. You will see `galaxium_user` and `galaxium_holds_{id}` appear.
4. Verify the error-wrapping issue from section 6, and fix it if you confirm it. A small change in the interceptor (unwrap `data.detail`) would fix it.
5. Skip `components/solar/` and `src/solar/` until you need them. They are self-contained three.js code.

### Where to make common changes

| I want to... | Edit |
|---|---|
| Add a page | New file in `src/pages/`, add a `<Route>` in `App.tsx`, optionally a link in `Header.tsx` |
| Add an API call | Function in `services/api.ts`, types in `types/index.ts`. Call `assertNotProxyError` if it goes through the Java proxy. |
| Add a backend endpoint | `server.py`, **above** the `FastApiMCP(app)` call (MCP tools are auto-generated from routes) |
| Add a colour or animation | `tailwind.config.js` |
| Add a reusable button, input or card | `components/common/` and export it in `index.ts` |
| Change hold length | `application.properties` (Java) **and** `HOLD_DURATION_MS` in `HoldRing.tsx` |
