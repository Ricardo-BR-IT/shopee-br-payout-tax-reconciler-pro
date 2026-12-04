"""
shopee-br-payout-tax-reconciler-pro: Financial Operations & Compliance Module
Automates Shopee Brazil settlement reconciliation, fee waterfalls (14% commission,
6% FSS, fixed item fee), tax calculations, and revenue leakage detection.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
import re

# Constants for Shopee Brazil Fee Structure
SHOPEE_BR_COMMISSION_STANDARD = Decimal("0.14")
SHOPEE_BR_COMMISSION_FSS = Decimal("0.06")
SHOPEE_BR_FIXED_ITEM_FEE = Decimal("3.00")

def _to_decimal(val: Any) -> Decimal:
    """Safe conversion to Decimal with 2 decimal places."""
    try:
        return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (TypeError, ValueError, decimal.InvalidOperation):
        return Decimal("0.00")

def calculate_fees(
    gross_sale: Decimal,
    is_fss: bool = True,
    fixed_fee: Decimal = SHOPEE_BR_FIXED_ITEM_FEE,
    item_count: int = 1
) -> Dict[str, Decimal]:
    """Calculate the precise Shopee Brazil fee waterfall."""
    commission_rate = SHOPEE_BR_COMMISSION_STANDARD + (SHOPEE_BR_COMMISSION_FSS if is_fss else Decimal("0.00"))
    commission_amount = (gross_sale * commission_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_fixed_fee = (fixed_fee * Decimal(item_count)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_platform_fees = commission_amount + total_fixed_fee
    return {
        "commission_rate": commission_rate,
        "commission_amount": commission_amount,
        "fixed_fee_total": total_fixed_fee,
        "total_platform_fees": total_platform_fees
    }

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Execute domain actions for Shopee Brazil reconciliation and margin analytics."""
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary.")

    # Extract inputs
    gross_sale = _to_decimal(payload.get("gross_sale_amount", 0))
    is_fss = bool(payload.get("is_frete_gratis_participant", True))
    fixed_fee = _to_decimal(payload.get("fixed_fee_per_item", SHOPEE_BR_FIXED_ITEM_FEE))
    item_count = int(payload.get("item_count", 1))
    
    fees = calculate_fees(gross_sale, is_fss, fixed_fee, item_count)

    if action == "calculate_net_margin_post_fees":
        shipping_subsidy = _to_decimal(payload.get("shipping_fee_subsidy", 0))
        ads_cost = _to_decimal(payload.get("ads_cost_attribution", 0))
        net_payout = gross_sale - fees["total_platform_fees"] + shipping_subsidy - ads_cost
        margin = (net_payout / gross_sale * 100) if gross_sale > 0 else Decimal("0.00")
        return {"action": action, "status": "success", "net_payout": float(net_payout), "margin_pct": float(margin.quantize(Decimal("0.01")))}

    elif action == "reconcile_order_payout":
        expected = gross_sale - fees["total_platform_fees"]
        actual = _to_decimal(payload.get("actual_bank_deposit", expected))
        return {"action": action, "order_sn": payload.get("order_sn"), "discrepancy": float((actual - expected).quantize(Decimal("0.01")))}

    elif action == "audit_settlement_discrepancies":
        orders = payload.get("orders_batch", [])
        total_disc = Decimal("0.00")
        for ord_item in orders:
            g = _to_decimal(ord_item.get("gross_sale_amount", 0))
            f = calculate_fees(g, ord_item.get("is_frete_gratis_participant", True), _to_decimal(ord_item.get("fixed_fee_per_item", 3.0)))
            exp = g - f["total_platform_fees"]
            act = _to_decimal(ord_item.get("actual_bank_deposit", exp))
            total_disc += (act - exp)
        return {"action": action, "net_cumulative_discrepancy": float(total_disc.quantize(Decimal("0.01")))}

    return {"action": action, "status": "error", "message": "Unknown action"}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classify and process incoming Shopee Open Platform webhook events."""
    mapping = {
        "ORDER_PAID": "reconcile_order_payout",
        "SETTLEMENT_AUDIT": "audit_settlement_discrepancies"
    }
    action = mapping.get(event_type.upper(), "calculate_net_margin_post_fees")
    result = execute_action(action, payload, tenant_ctx)
    return {"handled": True, "event_type": event_type, "result": result}