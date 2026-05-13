# LaunchMath Launch Plan

## Goal

Recover the first USD 99 Apple Developer Program account cost through paid downloads only.

No subscriptions, ads, paid traffic, backend, login, or in-app purchase.

## Positioning

LaunchMath is for indie developers deciding whether a paid App Store app can clear its launch cost.

The product page should make the buyer understand the job in one screen:

- choose a paid app price
- account for Apple commission and refunds
- see downloads needed to recover fixed cost
- compare price tiers
- export a launch memo

## App Store Connect Checklist

1. Agreements
   - Accept Paid Apps Agreement.
   - Complete tax and banking setup.

2. App record
   - Name: LaunchMath
   - Bundle ID: `com.xinyuan.launchmath`
   - SKU: `launchmath-ios-001`
   - Primary language: English
   - Category: Finance or Developer Tools if available for the account UI.

3. Pricing
   - Initial price: USD 4.99.
   - Do not enable subscriptions or in-app purchases.

4. Privacy
   - Data collection: none.
   - Tracking: no.
   - Third-party SDKs: none.
   - Network access: none required by version 1.0.

5. Screenshots
   - Capture 6.7-inch iPhone screenshots first.
   - Use all screenshots to show real app screens, not marketing slides.
   - Required story order:
     1. Break-even dashboard
     2. Assumptions editor
     3. Price ladder
     4. Launch memo
     5. Recommendation/checklist

6. Review notes
   - State that the app is a standalone offline calculator.
   - State that no login, purchase flow, subscription, ads, or network access is required.

7. Build
   - Set signing team in Xcode.
   - Archive Release build.
   - Upload from Xcode Organizer.

## First 72 Hours

Track only App Store Connect data:

- product page views
- downloads
- proceeds
- refunds
- crash reports

Do not add analytics SDKs for version 1.0. App Store Connect data is enough for the first paid-download validation and preserves the no-data-collection claim.

## Iteration Rules

Binary changes should deepen the product, not dilute the positioning.

Priority order:

1. Better screenshots and metadata.
2. Clearer recommendations in the app.
3. More exportable launch scenarios.
4. Local saved scenarios.
5. Localization after English listing is stable.

Avoid adding:

- accounts
- cloud sync
- ads
- subscriptions
- third-party analytics
- broad business-planning features

## Kill Criteria

Stop investing in LaunchMath and move to the next paid utility if all are true:

- App Store review passes.
- Product page gets at least 300 views.
- Price is tested at USD 4.99 and USD 2.99.
- Screenshots and subtitle are revised at least once.
- Paid downloads remain below 5 with no clear review or crash blocker.

The goal is not to defend one app forever. The goal is to build a repeatable paid-download account-recovery loop.
