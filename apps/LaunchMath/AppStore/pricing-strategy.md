# LaunchMath Pricing Strategy

## Launch Price

Recommended first price: USD 4.99.

This is the lowest price that still makes the USD 99 account-recovery story credible without asking for a high-trust purchase from a cold App Store visitor.

## Unit Economics

Assumptions:

- Apple Developer Program fixed cost: USD 99
- Apple commission: 30%
- Refund rate: 3%
- Target profit for first account loop: USD 198

| Price | Net after commission | Refund-adjusted net | Downloads to recover USD 99 | Downloads to reach 3x account loop |
| --- | ---: | ---: | ---: | ---: |
| USD 0.99 | USD 0.69 | USD 0.67 | 148 | 442 |
| USD 1.99 | USD 1.39 | USD 1.35 | 74 | 220 |
| USD 2.99 | USD 2.09 | USD 2.03 | 49 | 147 |
| USD 3.99 | USD 2.79 | USD 2.71 | 37 | 110 |
| USD 4.99 | USD 3.49 | USD 3.39 | 30 | 88 |
| USD 5.99 | USD 4.19 | USD 4.07 | 25 | 74 |
| USD 7.99 | USD 5.59 | USD 5.43 | 19 | 55 |
| USD 9.99 | USD 6.99 | USD 6.78 | 15 | 44 |
| USD 14.99 | USD 10.49 | USD 10.18 | 10 | 30 |
| USD 19.99 | USD 13.99 | USD 13.57 | 8 | 22 |

## Decision

Start at USD 4.99 unless the final screenshots and App Store keywords make the app feel like a professional developer tool rather than a casual calculator.

Move to USD 9.99 only after one of these is true:

- screenshots clearly show a polished decision tool, not a thin calculator
- first users are likely to be indie developers already spending on Apple, GitHub, domains, design tools, or AI tools
- app review passes and the product page can be optimized without changing the binary

Do not launch below USD 2.99. The required download count becomes too high for a no-ads, no-subscription, no-paid-traffic experiment.

## Price Test Plan

1. Submit version 1.0 at USD 4.99.
2. If impressions are low but product-page conversion is acceptable, keep price and improve keywords/screenshots first.
3. If conversion is low and there is no crash/review issue, improve screenshots and subtitle before lowering price.
4. If the app reaches 10 paid downloads with no refund signal, test USD 9.99.
5. If refund or review sentiment suggests value mismatch, improve feature depth before changing price.

## Storefront Notes

Before the app can sell as paid download, the Apple account holder must accept the Paid Apps Agreement in App Store Connect Tax and Banking.

Use one base price and let App Store Connect handle storefront-adjusted pricing unless a country-specific tax or purchasing-power decision is intentionally made later.
