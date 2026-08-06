from abc import  ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, Optional

@dataclass
class PaymentInitiationResult:
    """Normalized response from initiating a payment.
    
    Flow types:
    - 'redirect': The client app must redirect the user to `action_url` (e.g. Khalti, eSewa).
    - 'client_side': The client app will use the `client_secret` with a JS SDK (e.g. Stripe).
    """

    flow_type: str # 'redirect' | 'client_side'
    gateway_transaction_id: str
    action_url: Optional[str] = None
    client_secret: Optional[str] = None
    form_fields: Dict[str, Any] = field(default_factory=dict)
    raw_response: Dict[str, Any] = field(default_factory=dict)

@dataclass
class PaymentStatusResult:
    status: str  # 'PENDING' | 'PROCESSING' | 'SUCCEEDED' | 'FAILED'
    gateway_transaction_id: str
    raw_response: Dict[str, Any] = field(default_factory=dict)

@dataclass
class WebhookEventResult:
    event_id: str
    event_type: str
    gateway_transaction_id: str
    amount: float
    status: str # 'SUCCEEDED' | 'FAILED'
    raw_payload: Dict[str, Any] = field(default_factory=dict)

@dataclass
class RefundResult:
    status: str # 'SUCCEEDED' | 'FAILED'
    refund_id: str
    amount_refunded: float
    raw_response: Dict[str, Any] = field(default_factory=dict)

class PaymentGatewayAdapter(ABC):

    """Abstract Base Class (Interface) for all payment gateway integrations."""
    @abstractmethod
    def initiate_payment(self, amount: float, currency: str, metadata: Dict[str, Any]) -> PaymentInitiationResult:
        """Start a payment. 
        
        Returns the data the client application needs to complete the payment flow.
        """
        pass

    @abstractmethod
    def verify_payment(self, gateway_transaction_id: str) -> PaymentStatusResult:
        """Check the status of a payment directly with the provider."""
        pass

    @abstractmethod
    def handle_webhook(self, payload: Dict[str, Any], headers: Dict[str, str]) -> WebhookEventResult:
        """Verify the signature and normalize the incoming webhook event payload."""
        pass
    @abstractmethod
    def refund(self, gateway_transaction_id: str, amount: Optional[float] = None) -> RefundResult:
        """Issue a full or partial refund for a succeeded transaction."""
        pass