import uuid
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError

class TransactionStatus(models.TextChoices):
    PENDING = 'PENDING', 'Pending'
    PROCESSING = 'PROCESSING', 'Processing'
    SUCCEEDED = 'SUCCEEDED', 'Succeeded'
    FAILED = 'FAILED', 'Failed'
    REFUNDED = 'REFUNDED', 'Refunded'

class PaymentGateway(models.TextChoices):
    STRIPE = 'STRIPE', 'Stripe'
    KHALTI = 'KHALTI', 'Khalti'
    ESEWA = 'ESEWA', 'eSewa'

class Transaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    merchant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='NPR')
    status = models.CharField(
        max_length=20,
        choices=TransactionStatus.choices,
        default=TransactionStatus.PENDING
    )
    gateway = models.CharField(
        max_length=20,
        choices=PaymentGateway.choices
    )
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions'
        ordering = ['-created_at']

    def __str__(self):
        return f"Transaction {self.id} - {self.amount} {self.currency} ({self.status})"

    def transition_to(self, new_status):
        """Enforces transitions of the state machine.
        
        Valid transitions:
        - PENDING -> PROCESSING, SUCCEEDED, FAILED
        - PROCESSING -> SUCCEEDED, FAILED
        - SUCCEEDED -> REFUNDED
        """
        if self.status == new_status:
            return  # No-op if target status matches current status

        valid_transitions = {
            TransactionStatus.PENDING: {
                TransactionStatus.PROCESSING,
                TransactionStatus.SUCCEEDED,
                TransactionStatus.FAILED
            },
            TransactionStatus.PROCESSING: {
                TransactionStatus.SUCCEEDED,
                TransactionStatus.FAILED
            },
            TransactionStatus.SUCCEEDED: {
                TransactionStatus.REFUNDED
            },
        }

        allowed_next = valid_transitions.get(self.status, set())
        if new_status not in allowed_next:
            raise ValidationError(
                f"Invalid state transition from {self.status} to {new_status}."
            )
        
        self.status = new_status
        self.save(update_fields=['status', 'updated_at'])


class GatewayTransaction(models.Model):
    transaction = models.OneToOneField(
        Transaction,
        on_delete=models.CASCADE,
        related_name='gateway_transaction'
    )
    gateway_transaction_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )
    raw_response = models.JSONField(default=dict, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gateway_transactions'

    def __str__(self):
        return f"GatewayTransaction {self.gateway_transaction_id} for {self.transaction.id}"
