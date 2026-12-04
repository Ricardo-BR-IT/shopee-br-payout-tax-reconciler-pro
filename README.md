# shopee-br-payout-tax-reconciler-pro (SHOPEE)

Automates the reconciliation of Shopee settlement reports by calculating the exact net margin after applying the 14% commission, 6% FSS (Frete Grátis), and the R$ 3,00 fixed item fee per order. It flags discrepancies between expected payouts and actual bank deposits to prevent revenue leakage from hidden platform deductions.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/shopee/shopee-br-payout-tax-reconciler-pro
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/shopee/shopee-br-payout-tax-reconciler-pro/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/shopee/shopee-br-payout-tax-reconciler-pro`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/shopee-br-payout-tax-reconciler-pro/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
