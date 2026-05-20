import requests
import time
import hmac
import hashlib

BASE_URL = "https://testnet.binancefuture.com"


class BinanceFuturesClient:
    def __init__(self, api_key, api_secret):
        self.api_key = api_key
        self.api_secret = api_secret

    def ping(self):
        try:
            response = requests.get(f"{BASE_URL}/fapi/v1/ping")
            return response.status_code == 200
        except Exception:
            return False

    def _sign(self, params):
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        signature = hmac.new(
            self.api_secret.encode(),
            query_string.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature

    def place_order(self, symbol, side, order_type, quantity, price=None, stop_price=None):
        endpoint = "/fapi/v1/order"

        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "timestamp": int(time.time() * 1000)
        }

        if price:
            params["price"] = price
            params["timeInForce"] = "GTC"

        if stop_price:
            params["stopPrice"] = stop_price

        params["signature"] = self._sign(params)

        headers = {
            "X-MBX-APIKEY": self.api_key
        }

        response = requests.post(
            BASE_URL + endpoint,
            headers=headers,
            params=params
        )

        return response.json()