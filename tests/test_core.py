from app.channels import CHANNELS
from app.router import get_channel_order


def test_ml_router_returns_valid_route():
    category, order = get_channel_order("Your OTP is 482910. Do not share it.")
    assert category in {"urgent", "info", "promo"}
    assert set(order) == {"email", "sms", "push"}


def test_ml_router_promo_prefers_email():
    category, order = get_channel_order("Flash sale! Get 50% off with coupon SAVE20")
    assert category == "promo"
    assert order[0] == "email"


def test_channels_registry_contains_all_providers():
    assert set(CHANNELS.keys()) == {"email", "sms", "push"}


def test_channel_simulated_failures():
    assert CHANNELS["email"].send("a@b.com", "test [fail-email]") is False
    assert CHANNELS["sms"].send("+910000000000", "test [fail-sms]") is False
    assert CHANNELS["push"].send("device-1", "test [fail-push]") is False


def test_channel_success():
    assert CHANNELS["email"].send("a@b.com", "hello world") is True

