import hashlib
import hmac
import json
import threading
import urllib.request
import uuid
from abc import ABC, abstractmethod
from django.conf import settings


class PaymentProvider(ABC):
    """
    Abstract payment provider interface.
    Implementations handle order creation, client callback verification, and webhook verification.
    """

    @abstractmethod
    def create_order(self, *, invoice, amount_paise: int, student, metadata=None) -> dict:
        """
        Input: {invoice, amount_paise, student, metadata}
        Output: {provider_order_id, client_payload}
        """

    @abstractmethod
    def verify_payment(self, *, provider_order_id: str, provider_payment_id: str, signature: str) -> dict:
        """
        Input: {provider_order_id, provider_payment_id, signature}
        Output: {ok: bool, reason: str}
        """

    @abstractmethod
    def verify_webhook(self, *, headers: dict, raw_body: bytes) -> dict:
        """
        Input: {headers, raw_body}
        Output: {ok: bool, event: str, payment: dict}
        """


class MockProvider(PaymentProvider):
    """
    Simulated payment provider for v1 demo/testing.
    Uses HMAC-SHA256 signatures with MOCK_PAYMENT_SECRET.
    """

    @property
    def secret(self) -> str:
        return getattr(settings, 'MOCK_PAYMENT_SECRET', 'dev-mock-payment-secret-key')

    def compute_signature(self, provider_order_id: str, provider_payment_id: str) -> str:
        payload = f"{provider_order_id}:{provider_payment_id}".encode('utf-8')
        return hmac.new(self.secret.encode('utf-8'), payload, hashlib.sha256).hexdigest()

    def compute_webhook_signature(self, raw_body: bytes) -> str:
        return hmac.new(self.secret.encode('utf-8'), raw_body, hashlib.sha256).hexdigest()

    def create_order(self, *, invoice, amount_paise: int, student, metadata=None) -> dict:
        order_id = f"mock_ord_{uuid.uuid4().hex[:16]}"
        return {
            'provider_order_id': order_id,
            'client_payload': {
                'checkout_url': f"/mock-gateway/{order_id}",
                'order_id': order_id,
                'amount_paise': amount_paise,
            },
        }

    def verify_payment(self, *, provider_order_id: str, provider_payment_id: str, signature: str) -> dict:
        if not provider_order_id or not provider_payment_id or not signature:
            return {'ok': False, 'reason': 'Missing payment verification parameters.'}
        expected = self.compute_signature(provider_order_id, provider_payment_id)
        if hmac.compare_digest(expected, signature):
            return {'ok': True, 'reason': 'Verified'}
        return {'ok': False, 'reason': 'Invalid mock payment signature.'}

    def verify_webhook(self, *, headers: dict, raw_body: bytes) -> dict:
        # Normalize header lookup case-insensitively
        sig = None
        for k, v in headers.items():
            if k.lower() in ('x-mock-signature', 'http_x_mock_signature'):
                sig = v
                break
        if not sig:
            return {'ok': False, 'event': '', 'payment': {}, 'reason': 'Missing X-Mock-Signature header.'}

        expected = self.compute_webhook_signature(raw_body)
        if not hmac.compare_digest(expected, sig):
            return {'ok': False, 'event': '', 'payment': {}, 'reason': 'Invalid webhook HMAC signature.'}

        try:
            payload = json.loads(raw_body.decode('utf-8'))
        except Exception:
            return {'ok': False, 'event': '', 'payment': {}, 'reason': 'Invalid JSON webhook body.'}

        return {
            'ok': True,
            'event': payload.get('event', 'payment.captured'),
            'payment': payload.get('payment', {}),
        }

    def schedule_async_webhook(self, *, provider_order_id: str, provider_payment_id: str, amount_paise: int, webhook_url: str):
        """
        Asynchronously POSTs a signed payment.captured webhook after 2 seconds.
        """
        body_dict = {
            'event': 'payment.captured',
            'payment': {
                'provider_order_id': provider_order_id,
                'provider_payment_id': provider_payment_id,
                'amount_paise': amount_paise,
                'provider': 'MOCK',
            },
        }
        raw_body = json.dumps(body_dict).encode('utf-8')
        signature = self.compute_webhook_signature(raw_body)

        def _deliver():
            try:
                req = urllib.request.Request(
                    webhook_url,
                    data=raw_body,
                    headers={
                        'Content-Type': 'application/json',
                        'X-Mock-Signature': signature,
                    },
                    method='POST',
                )
                with urllib.request.urlopen(req, timeout=5):
                    pass
            except Exception:
                # Best-effort background delivery in demo mode
                pass

        timer = threading.Timer(2.0, _deliver)
        timer.daemon = True
        timer.start()


class RazorpayProvider(PaymentProvider):
    """
    Razorpay payment gateway stub.
    TODO: Implement using official Razorpay SDK; signature verification per Razorpay docs;
    replace MockProvider in settings (PAYMENT_PROVIDER='razorpay') only when ready.
    """

    def create_order(self, *, invoice, amount_paise: int, student, metadata=None) -> dict:
        # TODO: Implement using Razorpay SDK orders.create({'amount': amount_paise, 'currency': 'INR', ...})
        raise NotImplementedError("RazorpayProvider.create_order is not implemented in v1.")

    def verify_payment(self, *, provider_order_id: str, provider_payment_id: str, signature: str) -> dict:
        # TODO: Implement using Razorpay SDK utility.verify_payment_signature(...)
        raise NotImplementedError("RazorpayProvider.verify_payment is not implemented in v1.")

    def verify_webhook(self, *, headers: dict, raw_body: bytes) -> dict:
        # TODO: Implement using Razorpay SDK utility.verify_webhook_signature(...)
        raise NotImplementedError("RazorpayProvider.verify_webhook is not implemented in v1.")


def get_payment_provider(provider_name: str = None) -> PaymentProvider:
    name = (provider_name or getattr(settings, 'PAYMENT_PROVIDER', 'mock')).strip().lower()
    if name == 'mock':
        return MockProvider()
    if name == 'razorpay':
        return RazorpayProvider()
    raise ValueError(f"Unsupported PAYMENT_PROVIDER '{name}'.")
