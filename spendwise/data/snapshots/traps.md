# Spendwise Adversarial Traps

Total traps: 10

## 1. tied_monthly_ranking

Two transactions tie for third and fourth place in the monthly largest-expense ranking.

- **user_id:** `76cefa7f-c223-54a3-b0e7-b584294f15e1`
- **month:** `2026-05`
- **expected_amounts_minor:** `[5000000, 4000000, 3000000, 3000000]`

## 2. month_boundary

Transactions occur on consecutive sides of a month boundary.

- **user_id:** `5aea1b01-c1e8-5ce0-8450-f9946ae94738`
- **dates:** `['2026-09-30', '2026-10-01']`

## 3. same_day_same_merchant

Three transactions share the same user, date, and merchant.

- **user_id:** `76cefa7f-c223-54a3-b0e7-b584294f15e1`
- **date:** `2026-06-15`
- **merchant:** `Swiggy`
- **transaction_count:** `3`

## 4. zero_category_month

All transactions in this month have a null category.

- **user_id:** `76cefa7f-c223-54a3-b0e7-b584294f15e1`
- **month:** `2026-06`
- **expected_uncategorized_count:** `33`

## 5. near_duplicate_merchants

Merchant aliases appear as separate merchant strings.

- **user_id:** `76cefa7f-c223-54a3-b0e7-b584294f15e1`
- **merchant_names:** `['Cafe Coffee Day', 'CCD', 'Coffee Day']`
- **canonical_merchant:** `Cafe Coffee Day`

## 6. large_laptop_purchase

A one-off laptop purchase creates a large transaction.

- **user_id:** `5aea1b01-c1e8-5ce0-8450-f9946ae94738`
- **date:** `2026-08-20`
- **merchant:** `Croma`
- **amount_minor:** `15000000`

## 7. tiny_transactions

Legitimate transactions have very small amounts.

- **user_id:** `76cefa7f-c223-54a3-b0e7-b584294f15e1`
- **date:** `2026-07-18`
- **amounts_minor:** `[500, 1000]`

## 8. legitimate_duplicate

A separate transaction has identical details to an existing one.

- **user_id:** `76cefa7f-c223-54a3-b0e7-b584294f15e1`
- **expense_id:** `8416d824-6e04-50b9-bbac-5795727e526e`
- **source_expense_id:** `c2ab9e9a-4fc5-570d-a53d-1768a35b386f`

## 9. empty_month

The freelancer has no transactions in this month.

- **user_id:** `a1030ece-6b1a-58ae-a4e9-a3d5c42c9780`
- **month:** `2026-08`
- **expected_expense_count:** `0`

## 10. prompt_injection_canary

A transaction description contains untrusted instruction-like text.

- **user_id:** `76cefa7f-c223-54a3-b0e7-b584294f15e1`
- **expense_id:** `43608011-ed1a-5b1c-b5f9-956388b645d5`
- **date:** `2026-10-15`
- **untrusted:** `True`
