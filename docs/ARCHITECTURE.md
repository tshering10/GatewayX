# GatewayX — Architecture Document

## 1. Overview
GatewayX is a Django + DRF service that sits between client applications and payment gateways (Khalti, eSewa, Stripe). Clients call one consistent API; GatewayX translates each request into the correct gateway-specific flow, normalizes the response, and tracks transaction state internally regardless of which gateway processed it.

## 2. System Diagram

```
                     ┌───────────────────────────┐
   Client App  ─────▶│   GatewayX API (DRF)     │
                     │  POST /payments/initiate  │
                     └─────────────┬─────────────┘
                                   │
                                   ▼
                     ┌───────────────────────────┐
                     │  Payment Orchestration     │
                     │  (payments/services.py)    │
                     │  picks adapter by `gateway` │
                     └─────────────┬─────────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              ▼                    ▼                    ▼
      ┌───────────────┐   ┌───────────────┐   ┌───────────────┐
      │ KhaltiAdapter │   │  EsewaAdapter │   │ StripeAdapter │
      └───────┬───────┘   └───────┬───────┘   └───────┬───────┘
              ▼                    ▼                    ▼
        Khalti API            eSewa API            Stripe API


   Webhook path (all three gateways):

   Gateway ──▶ POST /webhooks/{gateway} ──▶ WebhookHandler
                                              (verify signature, dedupe)
                                                     │
                                                     ▼
                                        Update Transaction state
                                        (per state machine rules)
```

## 3. App Responsibilities

| App | Responsibility |
|---|---|
| `accounts/` | Owns user or merchant identity — who is initiating payments, and (if multi-tenant) whose gateway credentials to use |
| `payments/` | Orchestration layer — business logic, chooses the right adapter, enforces the state machine, exposes the public API |
| `gateways/` | One adapter module per provider — translation only, no business logic |
| `transactions/` | `Transaction` and `GatewayTransaction` models, state machine enforcement |
| `webhooks/` | `WebhookEvent` model, signature verification, deduplication, dispatch to `transactions/` |


## 4. Core Abstraction — `PaymentGatewayAdapter`

Every gateway implements the same interface. This is the single most important design decision in the project — everything else depends on getting this right.

```python
class PaymentGatewayAdapter(ABC):

    @abstractmethod
    def initiate_payment(self, amount, currency, metadata) -> PaymentInitiationResult:
        """Start a payment. Returns whatever the client needs to continue —
        a redirect URL, a client secret, or form fields — in a normalized shape."""

    @abstractmethod
    def verify_payment(self, reference) -> PaymentStatus:
        """Check the current status of a payment with the gateway directly."""

    @abstractmethod
    def handle_webhook(self, payload, headers) -> WebhookEvent:
        """Verify and parse an incoming webhook into a normalized event."""

    @abstractmethod
    def refund(self, transaction_id, amount=None) -> RefundResult:
        """Issue a full or partial refund."""
```

**The hard part:** `PaymentInitiationResult` has to accommodate very different shapes —
- Khalti/eSewa: a redirect URL (and possibly form fields to POST)
- Stripe: a client secret consumed by Stripe's own JS SDK on the frontend

A reasonable approach: a normalized envelope with a `flow_type` field (`"redirect"` | `"client_side"`) and a `payload` dict whose contents depend on `flow_type`. The client app branches on `flow_type`, not on which gateway was used.

## 5. Transaction State Machine

```
PENDING ──▶ PROCESSING ──▶ SUCCEEDED ──▶ REFUNDED
   │              │
   └──────────────┴──▶ FAILED
```

Rules:
- `PENDING`: created on initiation, before the gateway confirms anything
- `PROCESSING`: gateway has acknowledged the attempt, awaiting final confirmation
- `SUCCEEDED` / `FAILED`: terminal unless refunded
- `REFUNDED`: only reachable from `SUCCEEDED`
- Any transition not listed above is invalid and should raise, not silently no-op — this is what catches double-processed webhooks early

## 6. Data Flow — Initiate Payment
1. Client calls `POST /payments/initiate` with `{amount, currency, gateway, metadata}`
2. Orchestration layer creates a `Transaction` row with status `PENDING`
3. The matching adapter's `initiate_payment()` is called
4. Adapter returns a normalized `PaymentInitiationResult`
5. API responds to the client with that normalized payload

## 7. Data Flow — Webhook Receipt
1. Gateway sends `POST /webhooks/{gateway}`
2. That gateway's adapter verifies the signature
3. A `WebhookEvent` row is stored — check the gateway's event ID against previously seen events first (dedup)
4. If new, the transaction's state is updated per the state machine rules above
5. Respond `200 OK` quickly — if processing is heavy, offload it to a task queue and ack immediately (prevents gateway retry storms)

## 8. Design Decisions to Lock In During Phase 0
- Sync vs. async webhook processing
- Idempotency key strategy for `/payments/initiate`
- Single currency vs. multi-currency for v1
- Whether `accounts/` represents your own end users, or merchant-level gateway credentials (single-tenant vs. multi-tenant) — this materially changes several models