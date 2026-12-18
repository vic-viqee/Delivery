# AGENTS.md - AI/Agent Guide for Building Delivery

This document provides guidance for AI assistants and agents working on the Delivery project. It includes architecture decisions, patterns, guardrails, and specific instructions to prevent hallucinations and ensure consistent builds.

## Project Context

**Delivery** is a grocery delivery platform for Embu, Kenya. It uses a hybrid marketplace model (connecting customers to local shops + inventory management).

**Tech Stack:**
- Frontend: Next.js 16, React 19, shadcn/ui, Tailwind CSS v4, Zustand
- Backend: FastAPI (Python), SQLAlchemy, Pydantic
- Database: PostgreSQL
- Auth: JWT tokens
- Payments: M-Pesa (Safaricom)
- Maps: Mapbox GL JS

**Repository Root:** the directory containing `package.json` (locally `/home/viqee/Documents/projects/Delivery/web`). This is both the git root and the Next.js app root; `backend/` sits beside `src/`.

## Directory Structure

```
Delivery/                          # repository root = Next.js app
├── src/
│   ├── app/                       # Next.js App Router pages
│   │   ├── (main)/                # Home, products, cart, checkout, orders, addresses, account
│   │   ├── (auth)/                # Auth pages (login/register)
│   │   ├── rider/                 # Rider app pages (orders, earnings, apply)
│   │   ├── seller/                # Seller app pages (products, orders, earnings, apply)
│   │   ├── admin/                 # Admin pages (login, users, orders)
│   │   └── layout.tsx             # Root layout
│   ├── components/                # ui/ (shadcn, DO NOT MODIFY), layout/, address/, cart/, auth/, rider/, seller/, admin/, theme/
│   ├── stores/                    # Zustand stores
│   ├── lib/                       # Utilities (api.ts, utils.ts)
│   └── types/                     # TypeScript types
├── public/                        # Static assets (manifest.json, starter SVGs)
├── backend/                       # FastAPI backend
│   ├── app/
│   │   ├── main.py                # FastAPI entry point
│   │   ├── api/endpoints/         # Route handlers
│   │   ├── core/                  # Config, security, database
│   │   ├── models/                # SQLAlchemy models
│   │   └── schemas/               # Pydantic schemas
│   ├── init_db.py                 # Create tables + demo seed (idempotent)
│   ├── requirements.txt
│   ├── runtime.txt
│   ├── .env.example
│   └── .env                       # Local secrets (never committed)
├── .env.example                   # Frontend env template
├── .env.local                     # Local frontend env (never committed)
├── README.md                      # Human documentation
├── AGENTS.md                      # AI/Agent guide
└── FEATURES.md                    # Feature tracking
```

## Guardrails - DO NOT DO

### Frontend (Next.js)
1. **DO NOT modify files in `src/components/ui/`** - These are shadcn/ui components managed by the CLI
2. **DO NOT use non-existent shadcn components** - Always check if a component exists before importing
3. **DO NOT break the build** - Run `npm run build` after changes to verify
4. **DO NOT use deprecated Next.js patterns** - This uses App Router, NOT Pages Router
5. **DO NOT hardcode API URLs** - Use `NEXT_PUBLIC_API_URL` environment variable
6. **DO NOT use client components unnecessarily** - Keep components server-side when possible

### Adding shadcn Components
```bash
# CORRECT - Use shadcn CLI from the repository root
npx shadcn@latest add button card dialog

# INCORRECT - Manually creating shadcn components
```

### Backend (FastAPI)
1. **DO NOT create new endpoints without adding to main.py router**
2. **DO NOT use synchronous database operations in async endpoints**
3. **DO NOT commit sensitive data** - Never commit `.env` files
4. **DO NOT use print() for debugging** - Use proper logging

### Database
1. **DO NOT drop tables in production**
2. **DO NOT hardcode connection strings** - Use environment variables
3. **Follow the existing SQLAlchemy model patterns** in `backend/app/models/user.py`

## Building Guidelines

### Adding New Frontend Pages

1. **Create page in correct route group:**
   - `(main)/` for pages with navigation (Home, Cart, Orders, etc.)
   - `(auth)/` for authentication pages
   - `rider/` for rider app pages (with rider-layout)
   - `seller/` for seller app pages (with seller-layout)
   - Direct `app/` for public pages

2. **Add to layout if in (main):**
   - Pages under `(main)/` automatically get the MainLayout wrapper

3. **Use TypeScript:**
   ```typescript
   "use client"  // Only if client-side interactivity needed
   
   import { useState } from "react"
   import { Button } from "@/components/ui/button"
   ```

### Adding New Backend Endpoints

1. **Create endpoint file in `api/endpoints/`:**
   ```python
   # backend/app/api/endpoints/new_endpoint.py
   from fastapi import APIRouter, Depends, HTTPException
   from sqlalchemy.orm import Session
   from app.core.database import get_db
   from app.core.security import get_current_user
   
   router = APIRouter()
   
   @router.get("/")
   def get_items(db: Session = Depends(get_db)):
       return {"items": []}
   ```

2. **Register in main.py:**
   ```python
   from app.api.endpoints import new_endpoint
   app.include_router(new_endpoint.router, prefix="/api/new-endpoint", tags=["new-endpoint"])
   ```

### Adding New UI Components

1. **Use shadcn CLI from the repository root:**
   ```bash
   npx shadcn@latest add button
   ```

2. **Check existing components first:**
   ```bash
   ls src/components/ui/
   ```

### State Management (Zustand)

Use Zustand for global state. Pattern:

```typescript
// stores/cart.ts
import { create } from "zustand"
import { persist } from "zustand/middleware"

interface CartStore {
  items: CartItem[]
  addItem: (product: Product) => void
  removeItem: (productId: string) => void
  clearCart: () => void
}

export const useCartStore = create<CartStore>()(
  persist(
    (set, get) => ({
      items: [],
      addItem: (product) => {
        set((state) => ({
          items: [...state.items, { product, quantity: 1 }]
        }))
      },
      // ...
    }),
    { name: "delivery-cart" }  // LocalStorage key
  )
)
```
## API Patterns

### Hyper-Local Addressing (Embu Edge)
When working with addresses, always include the following fields to maintain our competitive edge:
- **nearest_stage**: The closest matatu/boda stage (e.g., "Dallas Stage").
- **plus_code**: Google Plus Code for high-precision unmapped locations.
- **voice_note_url**: URL to a verbal direction recording.

### Real-time Data Fetching
- **Frontend:** Utilize `useEffect` hooks with `Promise.all` for concurrent fetching of related data (e.g., categories and products on the Home page).
- **Debouncing:** Implement debouncing for search input to prevent excessive API calls.
- **Loading States:** Always provide visual feedback (skeletons, spinners) during data fetching.

### Rider & Seller Operations
- **Rider Workflow**: `toggleOnline` -> `getAvailableOrders` -> `acceptOrder` -> `updateOrderStatus`.
- **Seller Workflow**: `seller.orders` (Dashboard) -> `seller.products` (Inventory) -> `createProduct`.
- **Order Tracking**: Use `STATUS_STEPS` for consistent visual progress across Customer and Rider apps.

### Frontend API Client
...
Located in `src/lib/api.ts`. Use this pattern:

```typescript
import { api } from "@/lib/api"

// In a component:
const response = await api.products.list({ category: "fruits" })
```

### Backend Endpoint Pattern
```python
@router.post("", response_model=ResponseModel)
def create_item(
    item_data: CreateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)  # If auth needed
):
    # Validation
    # Business logic
    # Return response
```

## Database Patterns

### SQLAlchemy Model
```python
class ModelName(Base):
    __tablename__ = "table_name"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    related = relationship("RelatedModel", back_populates="model")
```

### Prisma (Future)
If migrating to Prisma, follow patterns in `src/types/` for type generation.

## Testing Guidelines

### Frontend (from the repository root)
```bash
npm run build      # Always verify build passes
npm run lint       # Check for linting errors
```

### Backend
```bash
cd backend
source venv/bin/activate
python init_db.py             # Create tables and demo data (safe to re-run)
uvicorn app.main:app --reload # Test server starts
```

### Manual Testing Flow
0. Make sure PostgreSQL is running (`sudo systemctl start postgresql` or `sudo service postgresql start` on Ubuntu/WSL) before starting the backend.
1. Start backend: `cd backend && source venv/bin/activate && python init_db.py && uvicorn app.main:app --reload`
2. Start frontend (new terminal, repository root): `npm run dev`
3. Check `curl http://localhost:8000/api/health`, then open http://localhost:3000
4. There is no automated test suite; see README.md → Testing (manual smoke checks)

## Common Patterns

### Dark/Light Mode
Use `next-themes` with shadcn/ui:
```typescript
"use client"
import { useTheme } from "next-themes"
const { theme, setTheme } = useTheme()
```

### Form Handling
Use native HTML forms with server actions, or React Hook Form + Zod for complex forms.

### Loading States
Use shadcn `Skeleton` component for loading states:
```typescript
{isLoading ? <Skeleton className="h-32 w-full" /> : <Content />}
```

### Error Handling
```typescript
try {
  await api.products.list()
} catch (error) {
  toast.error(error.message || "Something went wrong")
}
```

## Environment Variables

### Required for Development
Copy the committed templates, then edit if needed: `cp backend/.env.example backend/.env` and `cp .env.example .env.local`.

```
# Backend (backend/.env)
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/delivery
SECRET_KEY=dev-secret-key

# Frontend (.env.local) - optional; defaults to this value
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### For Production (Add Later)
```
M_PESA_CONSUMER_KEY=
M_PESA_CONSUMER_SECRET=
M_PESA_SHORTCODE=
M_PESA_PASSKEY=
MAPBOX_ACCESS_TOKEN=
OPENCAGE_API_KEY=
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=
```

## Styling Guidelines

### Use Tailwind Classes
```tsx
<div className="flex items-center justify-between p-4">
  <h1 className="text-xl font-bold">Title</h1>
</div>
```

### Mobile-First
- Design for mobile first
- Use `md:` prefix for desktop breakpoints
- Keep bottom navigation on mobile

### shadcn/ui Tokens
Use CSS variables for theming:
```tsx
className="bg-background text-foreground border-border"
```

## Import Aliases

Configured in `tsconfig.json`:
- `@/` → `src/` (frontend)
- `@/components/ui` → shadcn components
- `@/stores` → Zustand stores
- `@/lib` → utilities
- `@/types` → TypeScript types

## Version Information

- Next.js: 16.2.4 (requires Node.js 20.9+)
- React: 19
- Tailwind CSS: 4
- shadcn/ui: 4.5.0
- FastAPI: 0.104.1 (pinned in `backend/requirements.txt`)
- Python: 3.11 (`backend/runtime.txt`; pinned deps don't build on 3.14)
- PostgreSQL: 14+

## Important Notes

1. **LSP Errors in Backend**: Python LSP errors are false positives - the backend uses a virtual environment. Ignore them if `uvicorn app.main:app --reload` works.

2. **Build Must Pass**: Always run `npm run build` before concluding work on frontend changes.

3. **Update Documentation After EVERY Change**: When you make changes to the project, you MUST update the relevant documentation files:
   - **FEATURES.md**: Update checkmarks `[ ]` to `[x]` for completed features
   - **README.md**: Update if you add new setup steps, change architecture, or modify core functionality
   - **AGENTS.md**: Update if you add new patterns, change guardrails, or discover issues

4. **Demo Data**: Pages read from the FastAPI backend via `src/lib/api.ts`. Run `cd backend && python init_db.py` once to create tables and seed a small demo catalogue; without it the home page is empty. The script is idempotent.

## Workflow

1. **Before starting work**: Read this file and FEATURES.md
2. **During work**: Follow guardrails and patterns
3. **After work**: 
   - Run `npm run build` (frontend)
   - Run backend to verify it starts: `source venv/bin/activate && uvicorn app.main:app --reload`
   - Update FEATURES.md if feature completed
   - Update AGENTS.md if you discover issues or new patterns
   - Update README.md if you add new setup steps

## Questions or Edge Cases

If uncertain about:
- Adding a component: Use shadcn CLI first
- Backend patterns: Follow existing code in `api/endpoints/`
- Styling: Use Tailwind + shadcn tokens
- Types: Check `src/types/index.ts`

---

## Architecture - LEGO-Style Modular System (Future)

The project is designed to be modular. When the project grows, implement a feature registry to enable/disable modules.

### Feature Registry Pattern
```typescript
// src/config/features.ts
export const features = {
  auth: {
    enabled: true,
    provider: "phone", // or "google", "email"
  },
  addresses: {
    enabled: true,
    useEnhancedForm: true,
  },
  cart: { enabled: true },
  orders: { enabled: true },
  riders: { enabled: true },
  products: { source: "api" }, // or "demo"
  payments: { providers: ["mpesa", "card"] },
};
```

### Swapping Modules
| Need | Action |
|------|--------|
| Disable Auth | `features.auth.enabled = false` |
| Replace Address Form | Swap `components/address/address-form.tsx` |
| Demo Mode (no API) | `features.products.source = "demo"` |
| Remove Riders | `features.riders.enabled = false` |

---

This file is the source of truth for AI/agent operations. Update when architectural decisions change.