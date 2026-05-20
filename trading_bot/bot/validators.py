class ValidationError(Exception):
    pass


def validate_symbol(symbol):
    if not symbol:
        raise ValidationError("Symbol is required")
    return symbol.upper()


def validate_side(side):
    side = side.upper()

    if side not in ["BUY", "SELL"]:
        raise ValidationError("Side must be BUY or SELL")

    return side


def validate_order_type(order_type):
    order_type = order_type.upper()

    allowed = ["MARKET", "LIMIT", "STOP_MARKET"]

    if order_type not in allowed:
        raise ValidationError(f"Order type must be one of {allowed}")

    return order_type


def validate_quantity(quantity):
    try:
        quantity = float(quantity)

        if quantity <= 0:
            raise ValidationError("Quantity must be greater than 0")

        return quantity

    except ValueError:
        raise ValidationError("Invalid quantity")


def validate_price(price, order_type):
    if order_type == "LIMIT":
        if price is None:
            raise ValidationError("Price is required for LIMIT orders")

        try:
            return float(price)
        except ValueError:
            raise ValidationError("Invalid price")

    return None


def validate_stop_price(stop_price, order_type):
    if order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValidationError("Stop price required for STOP_MARKET")

        try:
            return float(stop_price)
        except ValueError:
            raise ValidationError("Invalid stop price")

    return None