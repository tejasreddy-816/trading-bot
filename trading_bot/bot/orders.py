from dataclasses import dataclass


@dataclass
class OrderResult:
    success: bool
    order_id: str = ""
    client_order_id: str = ""
    symbol: str = ""
    side: str = ""
    order_type: str = ""
    status: str = ""
    orig_qty: str = ""
    executed_qty: str = ""
    avg_price: str = ""
    price: str = ""
    error: str = ""


class OrderService:
    def __init__(self, client):
        self.client = client

    def place_market_order(self, symbol, side, quantity):
        response = self.client.place_order(
            symbol=symbol,
            side=side,
            order_type="MARKET",
            quantity=quantity
        )

        return self._build_result(response)

    def place_limit_order(self, symbol, side, quantity, price):
        response = self.client.place_order(
            symbol=symbol,
            side=side,
            order_type="LIMIT",
            quantity=quantity,
            price=price
        )

        return self._build_result(response)

    def place_stop_market_order(self, symbol, side, quantity, stop_price):
        response = self.client.place_order(
            symbol=symbol,
            side=side,
            order_type="STOP_MARKET",
            quantity=quantity,
            stop_price=stop_price
        )

        return self._build_result(response)

    def _build_result(self, response):
        if "orderId" in response:
            return OrderResult(
                success=True,
                order_id=str(response.get("orderId", "")),
                client_order_id=response.get("clientOrderId", ""),
                symbol=response.get("symbol", ""),
                side=response.get("side", ""),
                order_type=response.get("type", ""),
                status=response.get("status", ""),
                orig_qty=response.get("origQty", ""),
                executed_qty=response.get("executedQty", ""),
                avg_price=response.get("avgPrice", ""),
                price=response.get("price", "")
            )

        return OrderResult(
            success=False,
            error=str(response)
        )