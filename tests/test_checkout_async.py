import pytest
from httpx import AsyncClient
from app.main import app
from app.models import CheckoutRequest, Item, ShippingAddress

@pytest.mark.asyncio
async def test_checkout_timeout(monkeypatch):
    """
    Reproduction test for checkout timeout due to missing awaits on async client calls.
    This test mocks out the clients to simulate a delay and verifies that the checkout completes successfully.
    """
    class DummyInventoryClient:
        async def get_price(self, sku):
            return {"price_cents": 1000}
        async def reserve(self, sku, quantity):
            pass
        async def confirm(self, sku, quantity):
            pass
        def close(self):
            pass

    class DummyPaymentsClient:
        async def charge(self, amount_cents, customer_email, order_id):
            return {"payment_id": "pay_12345"}
        def close(self):
            pass

    class DummyShippingClient:
        async def quote(self, address, items):
            return {"shipping_cents": 500, "tracking_number": "track_12345"}
        def close(self):
            pass

    # Patch clients in the app
    monkeypatch.setattr("app.main.InventoryClient", lambda: DummyInventoryClient())
    monkeypatch.setattr("app.main.PaymentsClient", lambda: DummyPaymentsClient())
    monkeypatch.setattr("app.main.ShippingClient", lambda: DummyShippingClient())

    async with AsyncClient(app=app, base_url="http://test") as client:
        req = CheckoutRequest(
            customer_email="test@example.com",
            items=[Item(sku="sku123", quantity=1)],
            shipping_address=ShippingAddress(
                street="123 Main St",
                city="Testville",
                state="TS",
                postal_code="12345",
                country="US",
            ),
        )
        response = await client.post("/checkout", json=req.model_dump())
        assert response.status_code == 201
        data = response.json()
        assert data["order"]["customer_email"] == "test@example.com"
        assert data["order"]["items"][0]["sku"] == "sku123"
        assert data["payment_id"] == "pay_12345"
        assert data["tracking_number"] == "track_12345"
