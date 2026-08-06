import uuid
from typing import Dict, Any, Optional
from apps.gateways.base import (
    PaymentGatewayAdapter,
    PaymentInitiationResult,
    PaymentStatusResult,
    WebhookEventResult,
    RefundResult
)

class MockGatewayAdapter(PaymentGatewayAdapter):
    """A mock payment gateway adapter for local testing and development."""

    def initiate_payment(self, amount: float, currency: str, metadata: Dict[str, Any]) -> PaymentInitiationResult:
        gateway_tx_id = f"mock_tx_{uuid.uuid4().hex[:12]}"
        
        # We simulate the flow type based on a setting in metadata or default to redirect
        flow_type = metadata.get("flow_type", "redirect")
        
        if flow_type == "client_side":
            return PaymentInitiationResult(
                flow_type="client_side",
                gateway_transaction_id=gateway_tx_id,
                client_secret=f"mock_client_secret_{uuid.uuid4().hex}",
                raw_response={"status": "initiated", "id": gateway_tx_id}
            )
        else:
            return PaymentInitiationResult(
                flow_type="redirect",
                gateway_transaction_id=gateway_tx_id,
                action_url=f"https://mock-gateway.com/pay/{gateway_tx_id}",
                form_fields={"amount": str(amount), "currency": currency, "callback_url": "http://localhost:8000/callback"},
                raw_response={"status": "initiated", "id": gateway_tx_id}
            )

    def verify_payment(self, gateway_transaction_id: str) -> PaymentStatusResult:
        # Simulate a successful payment status check
        return PaymentStatusResult(
            status="SUCCEEDED",
            gateway_transaction_id=gateway_transaction_id,
            raw_response={"status": "succeeded", "id": gateway_transaction_id}
        )

    def handle_webhook(self, payload: Dict[str, Any], headers: Dict[str, str]) -> WebhookEventResult:
        # Simulate parsing a webhook
        tx_id = payload.get("id", "mock_tx_unknown")
        amount = payload.get("amount", 0.0)
        status = "SUCCEEDED" if payload.get("event") == "payment.success" else "FAILED"
        
        return WebhookEventResult(
            event_id=f"evt_{uuid.uuid4().hex[:8]}",
            event_type=payload.get("event", "payment.success"),
            gateway_transaction_id=tx_id,
            amount=float(amount),
            status=status,
            raw_payload=payload
        )

    def refund(self, gateway_transaction_id: str, amount: Optional[float] = None) -> RefundResult:
        refund_id = f"mock_ref_{uuid.uuid4().hex[:12]}"
        return RefundResult(
            status="SUCCEEDED",
            refund_id=refund_id,
            amount_refunded=amount if amount else 0.0,
            raw_response={"refund_id": refund_id, "status": "completed"}
        )
