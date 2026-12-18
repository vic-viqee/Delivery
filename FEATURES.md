# FEATURES.md - Feature Tracking for Delivery MVP

> A comprehensive feature list tracking what's built, what's remaining, and what's planned post-MVP.
> 
> Last Updated: December 18, 2026

## Legend
- `[x]` = Completed
- `[ ]` = Not started
- `[P]` = In progress

---

## Bug Fixes & Improvements (Latest)

- [x] Synced local checkout with GitHub `main`; committed setup docs, env templates and `init_db.py` (December 2026)
- [x] `backend/init_db.py` now creates tables and seeds demo products idempotently; README setup/testing rewritten for a fresh clone (December 2026)
- [x] Fixed `response_type` → `response_model` in all FastAPI endpoints (April 2026)
- [x] Added images.unsplash.com and res.cloudinary.com to Next.js image config (April 2026)
- [x] Enhanced address system with edge cases (April 2026):
  - Address type selector (house/apartment/compound/pickup_point)
  - Gate colour for apartments
  - Floor level selection
  - Turn-by-turn navigation directions (up to 3 turns)
  - Leave with neighbour option
  - Call before delivery option
  - Special notes field

---

## Phase 1: Core Platform (MVP)

### Authentication
- [x] Phone number registration
- [x] Password-based login
- [x] JWT token authentication
- [ ] Phone OTP verification (for production)
- [ ] Social login (Google, etc.)

### Customer App - Core Features
- [x] Home page with product categories
- [x] Product browsing (categories, search, filters)
- [x] Product details view
- [x] Shopping cart (add, remove, update quantity)
- [x] Persistent cart (localStorage via Zustand)
- [x] Checkout flow
- [x] Address selection
- [x] Payment method selection (M-Pesa, Card UI)
- [x] Order placement
- [x] Order list/history view
- [x] Order details view
- [x] User account page
- [ ] Push notifications for order updates
- [ ] Guest checkout (no account required)

### Address System (Key Differentiator)
- [x] Add new address with GPS coordinates
- [x] Landmark selection (dropdown + custom)
- [x] Delivery instructions
- [x] Neighborhood/estate name
- [x] Photo upload for location (UI only)
- [x] Multiple saved addresses
- [x] Default address selection
- [x] Edit existing address
- [x] Delete address
- [x] Address type selector (house/apartment/compound/pickup_point)
- [x] Apartment gate colour (privacy-friendly)
- [x] Floor level selection
- [x] Turn-by-turn navigation directions (up to 3 turns)
- [x] Leave with neighbour option
- [x] Call before delivery option
- [x] Special notes field
- [x] Nearest Stage Anchor (Embu-specific: May 2026)
- [x] Voice Note verbal directions (May 2026)
- [x] Plus Codes for precise mapping (May 2026)
- [x] Offline Address Sync (May 2026)
- [ ] Map-based address selection (integration remaining)

### PWA & Installability
- [x] PWA manifest
- [x] Installable on iOS/Android
- [ ] Offline product browsing (caching)
- [ ] Service worker for offline support
- [ ] Background sync for orders

### Backend - Core API
- [x] Authentication (register, login, me)
- [x] Products list with pagination
- [x] Products by category
- [x] Product search
- [x] Single product details
- [x] Orders create
- [x] Orders list (user)
- [x] Orders details
- [x] Order status update
- [x] Addresses CRUD (Enhanced with Hyper-Local fields: May 2026)
- [x] Rider Profile & Status Management (May 2026)
- [x] Seller Profile & Order Fetching (May 2026)
- [x] Health check endpoint

### Rider Features
- [x] Rider registration
- [x] Rider login/auth
- [x] Online/offline toggling (Fully integrated: May 2026)
- [x] Accept orders (Real-time integration: May 2026)
- [x] Order status updates (Picked Up -> In Transit -> Delivered: May 2026)
- [x] Order detail view (Enhanced with Nav & Voice: May 2026)
- [x] Location tracking
- [x] Earnings dashboard (Real-time calculation: May 2026)
- [x] Apply page

### Seller Features
- [x] Seller registration
- [x] Seller login/auth
- [x] Product management (list, add - API integrated: May 2026)
- [x] Order management (Real-time dashboard: May 2026)
- [x] Earnings dashboard (Today's Sales logic: May 2026)
- [x] Apply page

### Admin Features
- [x] Admin login
- [x] Dashboard with stats
- [x] Users management (approve/suspend riders/sellers)
- [x] All orders view

---

## Phase 2: Enhancement (Post-MVP)

### Payments
- [ ] M-Pesa STK push integration
- [ ] M-Pesa webhook handling
- [ ] Payment status verification
- [ ] Refund processing
- [ ] Card payment integration (Stripe)
- [ ] Wallet/credits system
- [ ] Loyalty points

### Maps & Location
- [ ] Mapbox integration for address selection
- [ ] Real-time rider tracking on map
- [ ] ETA calculations
- [ ] Route optimization for riders
- [ ] Geofencing for delivery zones

### Notifications
- [ ] Push notifications (web)
- [ ] SMS notifications
- [ ] Email notifications
- [ ] In-app notifications center

### Social & Reviews
- [ ] Product ratings
- [ ] Product reviews
- [ ] Store ratings
- [ ] Rider ratings

### Communication
- [ ] Real-time chat (customer-rider)
- [ ] Voice call masking
- [ ] In-app support chat

---

## Phase 3: Scale & Growth

### Advanced Features
- [ ] Multiple vendors/marketplaces
- [ ] Vendor pickup points
- [ ] Scheduled deliveries
- [ ] Subscription orders (recurring)
- [ ] Group buying (bulk discounts)
- [ ] Flash sales/deals
- [ ] Referral system
- [ ] Affiliate program

### Business Intelligence
- [ ] Analytics dashboard
- [ ] Sales reports
- [ ] Rider performance
- [ ] Vendor performance
- [ ] Customer insights

### Logistics
- [ ] Dynamic delivery pricing
- [ ] Multi-stop routing
- [ ] Heatmap for popular areas
- [ ] Demand prediction

### Expansion
- [ ] Multi-city support
- [ ] Different product categories (food, pharmacy, etc.)
- [ ] International payments
- [ ] Multiple languages

---

## UI/UX Features

### Design System
- [x] Light mode
- [x] Dark mode
- [x] Mobile-first responsive design
- [x] Bottom navigation (mobile)
- [x] Loading skeletons
- [ ] Empty states redesign
- [ ] Onboarding flow

### Pages Built
- [x] Home page
- [x] Search/browse page
- [x] Cart page
- [x] Checkout page
- [x] Orders list
- [x] Order details
- [x] Product details
- [x] Addresses management
- [x] Account page
- [x] Login page
- [x] Register page

---

## Technical Features

### State Management
- [x] Cart store (Zustand + persist)
- [x] Auth store (Zustand + persist)
- [x] Location/address store

### API Client
- [x] Centralized API client in lib/api.ts
- [ ] Request retry logic
- [ ] Request caching
- [ ] Offline queue

### Database
- [x] User model
- [x] Address model
- [x] Product model
- [x] Category model
- [x] Order model
- [x] OrderItem model
- [x] Seller model
- [x] Rider model
- [ ] Database migrations setup
- [ ] Seed data script

### Testing
- [ ] Frontend unit tests
- [ ] Frontend e2e tests
- [ ] Backend unit tests
- [ ] API integration tests

---

## Build & Deployment

### Build & Deployment

### Frontend Build
- [x] Next.js 16 setup
- [x] TypeScript configured
- [x] Tailwind CSS v4
- [x] shadcn/ui configured (~15 components)
- [x] Build passes without errors
- [x] Linting passes without errors

### Backend Setup
- [x] FastAPI setup
- [x] SQLAlchemy models
- [x] Pydantic schemas
- [x] JWT authentication
- [ ] Database migrations (Alembic)
- [ ] API documentation (Swagger)

### DevOps
- [ ] CI/CD pipeline
- [ ] Docker setup
- [ ] Environment configs
- [ ] Error monitoring (Sentry)
- [ ] Analytics (PostHog/GA)

---

## Phase 4: LEGO Modular Architecture (Planned)

### Feature Registry System
- [ ] Create `src/config/features.ts` for enabling/disabling features
- [ ] Feature toggle for: auth, addresses, cart, orders, riders, products
- [ ] Provider swapping: e.g., phone auth → Google auth → email-only

### Page Registry (Dynamic Routing)
- [ ] Create nav-registry that reads from features config
- [ ] Make navigation dynamic based on enabled features
- [ ] Support for custom page components per feature

### Store Abstraction
- [ ] Abstract store interfaces for swapping implementations
- [ ] Example: Swap Zustand with Redux/Jotai without changing pages

### API Adapter
- [ ] Swappable API client (REST ↔ GraphQL)
- [ ] Demo mode (no backend) for testing
- [ ] Mock data layer for development

---

## Summary

| Category | Completed | Remaining |
|----------|-----------|------------|
| Core Features | 15 | 3 |
| Address System | 9 | 1 |
| PWA | 1 | 3 |
| Backend API | 12 | 0 |
| Rider Features | 9 | 0 |
| Seller Features | 6 | 0 |
| Admin Features | 4 | 0 |
| Phase 2 | 0 | 24 |
| Phase 3 | 0 | 14 |
| UI Pages | 12 | 0 |
| Technical | 8 | 4 |
| **Total** | **78** | **45** |

**MVP Completion: ~64%**

---

## How to Update This File

After completing a feature:
1. Find the feature in the appropriate section
2. Change `[ ]` to `[x]`
3. Add the date it was completed
4. If there were related issues or PRs, add links

Example:
```markdown
- [x] Push notifications for order updates (Completed: April 2026)
```

---

Last updated: April 28, 2026 (Admin + Onboarding added)