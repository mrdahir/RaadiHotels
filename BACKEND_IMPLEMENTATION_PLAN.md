# RaadiHotels – Backend Implementation Plan

## Status: Phase 1-3 IMPLEMENTED

All components below have been built and migrations applied.

---

## Deferred-Payment Booking Flow (CONFIRMED_ON_ARRIVAL)

```
Guest searches → selects property → checks availability (HTMX)
    → clicks "Request to book" (POST /bookings/create/)
        → BookingService.create_booking()  [atomic, idempotent]
            → Lock property + availability rows (select_for_update)
            → Day-by-day pricing calculation
            → Commission stored immutably (15%)
            → Booking created with status=PENDING
        → BookingService.confirm_on_arrival()  [immediate]
            → Status: PENDING → CONFIRMED_ON_ARRIVAL
            → No Payment record required
            → Guest pays at property on arrival
        → Redirect to /bookings/<uuid>/
            → Status badge: "Confirmed – Pay at Property"

State Machine (updated):
    PENDING → CONFIRMED (future: after online payment)
    PENDING → CONFIRMED_ON_ARRIVAL (current: pay at property)
    CONFIRMED / CONFIRMED_ON_ARRIVAL → CHECKED_IN → COMPLETED
    PENDING / CONFIRMED / CONFIRMED_ON_ARRIVAL → CANCELLED (soft-delete)
```

---

## Phase 1: Host CRUD + Booking Flow ✅

### New Files Created
| File | Purpose |
|---|---|
| `properties/forms.py` | PropertyForm (with amenity M2M), AvailabilityForm, PropertyImageForm |
| `properties/views_host.py` | 9 views: list, create, edit, toggle, availability CRUD, image CRUD |
| `properties/urls_host.py` | URL routes under `/host/properties/...` |
| `properties/models.py` | Added `PropertyImage` model, `cancellation_policy` FK on Property |
| `bookings/models.py` | Added `CONFIRMED_ON_ARRIVAL` status |
| `bookings/services/booking_service.py` | Added `confirm_on_arrival()`, `check_in()`, `complete()` |
| `bookings/views.py` | Updated `booking_create` to auto-confirm, added `booking_confirm` |

### Host CRUD URL Table
| URL | View | Method | Auth | HTMX |
|---|---|---|---|---|
| `/host/properties/` | `host_property_list` | GET | host_required | No |
| `/host/properties/create/` | `host_property_create` | GET/POST | host_required | No |
| `/host/properties/<uuid>/edit/` | `host_property_edit` | GET/POST | host_required | No |
| `/host/properties/<uuid>/toggle/` | `host_property_toggle` | POST | host_required | No |
| `/host/properties/<uuid>/availability/` | `host_availability` | GET/POST | host_required | Yes (add row) |
| `/host/properties/<uuid>/availability/<uuid>/delete/` | `host_availability_delete` | POST | host_required | Yes (remove row) |
| `/host/properties/<uuid>/images/` | `host_images` | GET/POST | host_required | Yes (upload) |
| `/host/properties/<uuid>/images/<uuid>/delete/` | `host_image_delete` | POST | host_required | Yes (remove) |
| `/host/properties/<uuid>/images/<uuid>/primary/` | `host_image_set_primary` | POST | host_required | Yes (swap) |

### Templates Created
- `templates/properties/host/list.html`
- `templates/properties/host/form.html`
- `templates/properties/host/availability.html`
- `templates/properties/host/images.html`
- `templates/properties/host/partials/availability_rows.html`
- `templates/properties/host/partials/image_grid.html`

---

## Phase 2: Reviews + Messaging ✅

### Reviews System
| URL | View | Method | Auth | HTMX |
|---|---|---|---|---|
| `/reviews/create/` | `review_create` | POST | @login_required | No |
| `/reviews/property/<slug>/` | `property_reviews` | GET | No | Yes (infinite scroll) |

**Constraints enforced:**
- `unique_together = [["property", "author"]]` – one review per guest per property
- `OneToOneField(Booking)` – review must link to a booking
- Booking must have `status=COMPLETED` before review is allowed
- `can_review` context flag exposed in booking detail

### Messaging System (New App)
| URL | View | Method | Auth | HTMX |
|---|---|---|---|---|
| `/messages/` | `inbox` | GET | @login_required | No |
| `/messages/create/` | `thread_create` | POST | @login_required | No |
| `/messages/<uuid>/` | `thread_detail` | GET | @login_required | Yes (poll every 5s) |
| `/messages/<uuid>/send/` | `send_message` | POST | @login_required | Yes (append) |

**New Models:**
- `Thread`: guest FK, host FK, property FK, optional booking FK
- `Message`: thread FK, sender FK, body, read_at

**HTMX Polling:** `hx-trigger="every 5s"` on message list for near-real-time chat.

### Templates Created
- `templates/reviews/property_reviews.html`
- `templates/reviews/partials/review_list.html`
- `templates/messaging/inbox.html`
- `templates/messaging/thread.html`
- `templates/messaging/partials/messages.html`

---

## Phase 3: Search Optimization + Dashboard Analytics ✅

### Search Enhancement (SQLite-Compatible)
**Ranking via `Case/When` annotation:**
```python
annotate(relevance=Case(
    When(title__icontains=q, then=Value(3)),    # title match = highest
    When(city__icontains=q, then=Value(2)),      # city match = medium
    When(description__icontains=q, then=Value(1)), # description = lowest
    default=Value(0),
)).order_by("-relevance", "-created_at")
```

**New filters added:** `min_price`, `max_price`, `guests`, `property_type`

### Enhanced Dashboards
| Role | Dynamic Data |
|---|---|
| **Traveler** | `upcoming_count`, `past_count`, `review_count`, `recent_bookings` (last 5) |
| **Host** | `active_listings`, `pending_bookings`, `revenue_ytd`, `avg_rating`, `recent_bookings` |
| **Admin** | `total_users`, `total_properties`, `total_bookings`, `total_revenue` |

---

## New Model Summary

### PropertyImage
```
id             UUIDField (PK)
property       FK → Property (CASCADE)
image          ImageField (upload_to="properties/%Y/%m/")
caption        CharField(255, blank)
is_primary     BooleanField (default=False)
order          PositiveIntegerField (default=0)
created_at     DateTimeField (auto_now_add)
```

### Thread (messaging)
```
id             UUIDField (PK)
property       FK → Property (CASCADE)
booking        FK → Booking (SET_NULL, nullable)
guest          FK → User (CASCADE)
host           FK → User (CASCADE)
subject        CharField(255, blank)
created_at     DateTimeField (auto_now_add)
updated_at     DateTimeField (auto_now)
```

### Message (messaging)
```
id             UUIDField (PK)
thread         FK → Thread (CASCADE)
sender         FK → User (CASCADE)
body           TextField
read_at        DateTimeField (nullable)
created_at     DateTimeField (auto_now_add)
```

---

## HTMX Endpoint Registry (Updated)

| # | Endpoint | Trigger | Target | Swap | Purpose |
|---|---|---|---|---|---|
| 1 | `GET /properties/?page=N` | `intersect once` | `#property-cards` | `beforeend` | Infinite scroll |
| 2 | `GET /search/suggest/?q=...` | `keyup changed delay:300ms` | `#search-suggestions` | `outerHTML` | Live autocomplete |
| 3 | `GET /search/availability/<uuid>/` | `change delay:300ms` | `#availability-result` | `outerHTML` | Availability check |
| 4 | `POST /host/.../availability/` | form submit | `#availability-rows` | `outerHTML` | Add availability row |
| 5 | `POST /host/.../availability/.../delete/` | form submit | `#availability-rows` | `outerHTML` | Remove availability |
| 6 | `POST /host/.../images/` | form submit | `#image-grid` | `outerHTML` | Upload images |
| 7 | `POST /host/.../images/.../delete/` | form submit | `#image-grid` | `outerHTML` | Delete image |
| 8 | `POST /host/.../images/.../primary/` | form submit | `#image-grid` | `outerHTML` | Set primary image |
| 9 | `GET /messages/<uuid>/` | `every 5s` | `#message-list` | `outerHTML` | Poll new messages |
| 10 | `POST /messages/<uuid>/send/` | form submit | `#message-list` | `outerHTML` | Send message |
| 11 | `GET /reviews/property/<slug>/?page=N` | `intersect once` | `#review-list` | `beforeend` | Review infinite scroll |

---

## Cancellation Policy Enforcement

Property now has `cancellation_policy` FK → `CancellationPolicy` (nullable).
`RefundService.calculate_refund()` uses timeline-based rules:
- ≥14 days before check-in: **100% refund**
- ≥7 days before check-in: **50% refund**
- <7 days: **0% refund**

---

## SQLite Limitations & PostgreSQL Migration Checklist

| SQLite Workaround | PostgreSQL Equivalent |
|---|---|
| `icontains` Q-object search with `Case/When` ranking | `SearchVector` + `SearchQuery` + `SearchRank` with GIN index |
| `select_for_update()` (SQLite ignores row locks) | Native row-level locking with `skip_locked=True` |
| `select_for_update(skip_locked=True)` (silently ignored) | Actually skips locked rows for concurrent booking |
| Standard `Index` on (property, start_date, end_date) | `GiST` index with `ExclusionConstraint` on daterange |
| `CharField` for property search | `SearchVectorField` + `GinIndex` on `PropertySearch` model |
| `LocMemCache` | `django-redis` with separate cache DBs |
| `CELERY_TASK_ALWAYS_EAGER = True` | Redis broker with real Celery workers |
| No `JSONField` usage | Can add `JSONField` for flexible metadata |

### Migration Steps:
1. Switch `ENGINE` in settings to `django.db.backends.postgresql`
2. Create PostgreSQL database and run `migrate`
3. Enable `pg_trgm` extension: `CREATE EXTENSION pg_trgm;`
4. Wire `PropertySearch.search_vector` into `SearchService`
5. Add `ExclusionConstraint` on availability to prevent overlapping ranges
6. Switch caches to `django-redis`
7. Configure real Celery broker/workers
8. Test `select_for_update(skip_locked=True)` under concurrent load

---

## Complete URL Map (All Routes)

| Prefix | Include | Routes |
|---|---|---|
| `/` | `core.urls_main` | `home` |
| `/health/` | `core.urls` | Health check (JSON) |
| `/offline/` | `core.urls_offline` | PWA offline page |
| `/admin/` | Django admin | Admin panel |
| `/accounts/` | `accounts.urls` | Auth (login/logout/register/dashboard/gdpr) |
| `/properties/` | `properties.urls` | Public property list + detail |
| `/host/` | `properties.urls_host` | Host CRUD (9 endpoints) |
| `/bookings/` | `bookings.urls` | Create, detail, cancel, confirm |
| `/payments/` | `payments.urls` | (empty – future phase) |
| `/reviews/` | `reviews.urls` | Create review, property reviews |
| `/search/` | `search.urls` | Search, suggest, availability |
| `/notifications/` | `notifications.urls` | (empty – future phase) |
| `/messages/` | `messaging.urls` | Inbox, thread, send |
