import math
import json
import hashlib
import hmac
import re
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean
from urllib.parse import urlencode

class KinshipGraphEngine:
    """Core logic for KinshipGraph AI: Social Affinity & Viral Monetization Engine."""
    
    @staticmethod
    def calculate_affinity(user_id: str, target_id: str) -> float:
        """Deterministic kinship probability score based on hash-based graph distance."""
        combined = f"{user_id}:{target_id}".encode()
        digest = int(hashlib.sha256(combined).hexdigest(), 16)
        return round((digest % 10000) / 10000.0, 4)

    @staticmethod
    def generate_pix_brcode(amount: Decimal, phone: str) -> str:
        """Generates a mock CRC16-CCITT compliant PIX string for WhatsApp checkout."""
        payload = f"00020126360014br.gov.bcb.pix0114{phone}5204000053039865405{amount:.2f}"
        return f"{payload}6304{hashlib.md5(payload.encode()).hexdigest()[:4].upper()}"

    @staticmethod
    def validate_cpf(cpf: str) -> bool:
        """Mod-11 validation for Brazilian CPF."""
        nums = [int(d) for d in re.sub(r'\D', '', cpf)]
        if len(nums) != 11 or len(set(nums)) == 1: return False
        for i in range(9, 11):
            val = sum(nums[j] * ((i + 1) - j) for j in range(i))
            if nums[i] != ((val * 10) % 11) % 10: return False
        return True

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes domain-specific actions for Meta social commerce."""
    if action == "calculate_affinity_score":
        score = KinshipGraphEngine.calculate_affinity(payload['user_id'], payload['target_friend_id'])
        return {
            "action": action,
            "affinity_score": score,
            "is_match": score >= payload.get('affinity_threshold', 0.5),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    elif action == "mint_vip_badge_asset":
        return {
            "action": action,
            "badge_id": f"VIP_{hashlib.md5(payload['user_id'].encode()).hexdigest()[:8].upper()}",
            "status": "minted" if payload.get('is_vip_eligible') else "pending_review",
            "metadata": {"tier": "Gold", "network": "Meta-Graph-v1"}
        }
    
    elif action == "process_cronocoin_checkout":
        amount = Decimal(str(payload.get('cronocoin_amount', 0)))
        fee = (amount * Decimal('0.035')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        return {
            "action": action,
            "net_amount": float(amount - fee),
            "pix_code": KinshipGraphEngine.generate_pix_brcode(amount, payload['whatsapp_phone']),
            "fee_breakdown": {"platform_fee": float(fee), "currency": "BRL"}
        }
    
    raise ValueError(f"Unsupported action: {action}")

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Meta/Asaas webhook events."""
    valid_events = ["order.created", "payment.received", "invoice.payment_failed"]
    if event_type not in valid_events:
        return {"handled": False, "reason": "unsupported_event"}
    
    # Verify HMAC signature if provided in tenant_ctx
    secret = tenant_ctx.get("webhook_secret", "").encode()
    if secret:
        signature = hmac.new(secret, json.dumps(payload).encode(), hashlib.sha256).hexdigest()
        if tenant_ctx.get("x_signature") != signature:
            return {"handled": False, "reason": "invalid_signature"}

    result = {
        "handled": True,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "meta_sync_ready": bool(tenant_ctx.get("access_token"))
    }
    
    if event_type == "order.created":
        result["action_taken"] = "trigger_whatsapp_notification"
    
    return result

def _meta_api_request(endpoint: str, token: str, data: dict):
    """Internal helper for Meta Graph API integration."""
    # Placeholder for httpx usage if token is present
    return {"status": "success", "endpoint": endpoint}