from django.test import TestCase
from apps.gateways.providers.mock_adapter import MockGatewayAdapter

class MockGatewayAdapterTestCase(TestCase):
    def setUp(self):
        self.adapter = MockGatewayAdapter()

    def test_initiate_payment_redirect_flow(self):
        result = self.adapter.initiate_payment(
            amount=500.00,
            currency="NPR",
            metadata={"flow_type": "redirect"}
        )
        self.assertEqual(result.flow_type, "redirect")
        self.assertTrue(result.action_url.startswith("https://mock-gateway.com/pay/"))
        self.assertIn("amount", result.form_fields)

    def test_initiate_payment_client_side_flow(self):
        result = self.adapter.initiate_payment(
            amount=500.00,
            currency="USD",
            metadata={"flow_type": "client_side"}
        )
        self.assertEqual(result.flow_type, "client_side")
        self.assertIsNotNone(result.client_secret)
        self.assertIsNone(result.action_url)

    def test_verify_payment(self):
        result = self.adapter.verify_payment("mock_tx_12345")
        self.assertEqual(result.status, "SUCCEEDED")
        self.assertEqual(result.gateway_transaction_id, "mock_tx_12345")
