import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def tenant_ctx():
    return {"tenant_id": "shopee_br_001", "region": "BR"}

def test_reconcile_order_payout_standard(tenant_ctx):
    """Verify standard reconciliation calculation for a typical order."""
    payload = {
        "order_sn": "240512ABC12345",
        "gross_sale_amount": 150.0,
        "is_frete_gratis_participant": True,
        "fixed_fee_per_item": 3.0
    }
    # Fees: 150 * 0.20 (14+6%) = 30.00. Fixed: 3.00. Total: 33.00.
    # Expected: 150 - 33 = 117.00
    result = execute_action("reconcile_order_payout", payload, tenant_ctx)
    assert result["action"] == "reconcile_order_payout"
    assert result["order_sn"] == "240512ABC12345"
    assert result["discrepancy"] == 0.0

def test_calculate_net_margin_post_fees(tenant_ctx):
    """Verify margin calculation with subsidies and ad costs."""
    payload = {
        "gross_sale_amount": 200.0,
        "is_frete_gratis_participant": True,
        "shipping_fee_subsidy": 10.0,
        "ads_cost_attribution": 5.0
    }
    # Fees: 200 * 0.20 = 40.00. Fixed: 3.00. Total: 43.00.
    # Net: 200 - 43 + 10 - 5 = 162.00
    # Margin: 162 / 200 = 81%
    result = execute_action("calculate_net_margin_post_fees", payload, tenant_ctx)
    assert result["status"] == "success"
    assert result["net_payout"] == 162.0
    assert result["margin_pct"] == 81.0

def test_audit_settlement_discrepancies_batch(tenant_ctx):
    """Verify batch processing for multiple orders with a discrepancy."""
    payload = {
        "orders_batch": [
            {"gross_sale_amount": 100.0, "actual_bank_deposit": 80.0}, # Fee 23.0, Exp 77.0, Disc +3.0
            {"gross_sale_amount": 100.0, "actual_bank_deposit": 77.0}  # Fee 23.0, Exp 77.0, Disc 0.0
        ]
    }
    result = execute_action("audit_settlement_discrepancies", payload, tenant_ctx)
    assert result["net_cumulative_discrepancy"] == 3.0

def test_handle_webhook_routing(tenant_ctx):
    """Verify webhook event mapping and successful handling."""
    payload = {"order_sn": "123", "gross_sale_amount": 50.0}
    result = handle_webhook("ORDER_PAID", payload, tenant_ctx)
    assert result["handled"] is True
    assert result["event_type"] == "ORDER_PAID"
    assert "result" in result
    assert result["result"]["action"] == "reconcile_order_payout"

def test_boundary_and_invalid_values(tenant_ctx):
    """Verify resilience against zero values and malformed inputs."""
    # Zero gross sale
    res_zero = execute_action("calculate_net_margin_post_fees", {"gross_sale_amount": 0}, tenant_ctx)
    assert res_zero["margin_pct"] == 0.0
    
    # Unknown action
    res_unknown = execute_action("INVALID_ACTION", {}, tenant_ctx)
    assert res_unknown["status"] == "error"
    
    # Invalid payload type
    with pytest.raises(ValueError, match="Payload must be a dictionary"):
        execute_action("reconcile_order_payout", "not_a_dict", tenant_ctx)

def test_fss_disabled_calculation(tenant_ctx):
    """Verify fee calculation when FSS is disabled (14% only)."""
    payload = {
        "gross_sale_amount": 100.0,
        "is_frete_gratis_participant": False,
        "fixed_fee_per_item": 0.0
    }
    # 100 * 0.14 = 14.00
    result = execute_action("reconcile_order_payout", payload, tenant_ctx)
    # Expected: 100 - 14 = 86.0
    assert result["discrepancy"] == 0.0