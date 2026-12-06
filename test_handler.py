import pytest
import json
import hmac
import hashlib
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "user_id": "fb_1029384756",
        "target_friend_id": "fb_9876543210",
        "affinity_threshold": 0.85,
        "cronocoin_amount": 500,
        "is_vip_eligible": True,
        "whatsapp_phone": "+5511999998888"
    }

def test_calculate_affinity_score_invariants(base_payload):
    """Verifies deterministic affinity score and match logic."""
    result = execute_action("calculate_affinity_score", base_payload, {})
    
    assert result["action"] == "calculate_affinity_score"
    assert isinstance(result["affinity_score"], float)
    assert 0.0 <= result["affinity_score"] <= 1.0
    assert isinstance(result["is_match"], bool)
    assert "timestamp" in result

def test_action_edge_cases():
    """Tests VIP minting and financial calculation edge cases."""
    # Test VIP logic
    vip_payload = {"user_id": "user_123", "is_vip_eligible": False}
    vip_res = execute_action("mint_vip_badge_asset", vip_payload, {})
    assert vip_res["status"] == "pending_review"
    assert vip_res["badge_id"].startswith("VIP_")

    # Test Cronocoin fee calculation (3.5% of 1000 = 35.00 fee, 965.00 net)
    finance_payload = {"cronocoin_amount": 1000, "whatsapp_phone": "123456789"}
    fin_res = execute_action("process_cronocoin_checkout", finance_payload, {})
    assert fin_res["net_amount"] == 965.00
    assert fin_res["fee_breakdown"]["platform_fee"] == 35.00
    assert "pix_code" in fin_res

def test_handle_webhook_success():
    """Verifies valid webhook processing with HMAC signature."""
    secret = "super-secret-key"
    payload = {"order_id": "ord_999"}
    signature = hmac.new(
        secret.encode(), 
        json.dumps(payload).encode(), 
        hashlib.sha256
    ).hexdigest()
    
    ctx = {"webhook_secret": secret, "x_signature": signature, "access_token": "tok_123"}
    result = handle_webhook("order.created", payload, ctx)
    
    assert result["handled"] is True
    assert result["event_type"] == "order.created"
    assert result["meta_sync_ready"] is True
    assert result["action_taken"] == "trigger_whatsapp_notification"

def test_boundary_and_invalid_inputs():
    """Tests resilience against invalid actions and malformed data."""
    # Test unsupported action
    with pytest.raises(ValueError, match="Unsupported action"):
        execute_action("invalid_action", {}, {})

    # Test invalid webhook event
    res = handle_webhook("unknown.event", {}, {})
    assert res["handled"] is False
    assert res["reason"] == "unsupported_event"

    # Test invalid HMAC signature
    ctx = {"webhook_secret": "secret", "x_signature": "wrong_sig"}
    res = handle_webhook("payment.received", {"data": "test"}, ctx)
    assert res["handled"] is False
    assert res["reason"] == "invalid_signature"

    # Test zero amount edge case
    zero_payload = {"cronocoin_amount": 0, "whatsapp_phone": "000"}
    zero_res = execute_action("process_cronocoin_checkout", zero_payload, {})
    assert zero_res["net_amount"] == 0.0
    assert zero_res["fee_breakdown"]["platform_fee"] == 0.0

def test_affinity_deterministic_consistency():
    """Ensures the same inputs always yield the same affinity score."""
    p = {"user_id": "A", "target_friend_id": "B", "affinity_threshold": 0.5}
    res1 = execute_action("calculate_affinity_score", p, {})
    res2 = execute_action("calculate_affinity_score", p, {})
    assert res1["affinity_score"] == res2["affinity_score"]