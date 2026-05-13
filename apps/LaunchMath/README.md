# LaunchMath

LaunchMath is the first paid iOS app experiment in this repository.

It is a native SwiftUI app for indie developers pricing paid-download App Store launches. The core job is to answer one question before release: how many paid downloads are needed to recover fixed costs, including the USD 99 Apple Developer Program account cost.

## Product Rules

- Paid download only.
- No subscriptions.
- No ads.
- No paid acquisition dependency.
- No backend dependency.
- No account login.
- No data collection.

## Build

```sh
xcodebuild -project apps/LaunchMath/LaunchMath.xcodeproj -scheme LaunchMath -destination 'generic/platform=iOS Simulator' build
```

## Test Build

```sh
xcodebuild build-for-testing -project apps/LaunchMath/LaunchMath.xcodeproj -scheme LaunchMath -destination 'generic/platform=iOS Simulator'
```

`xcodebuild test` may fail if the local simulator is in an invalid CoreSimulator state. Use Xcode or reset the simulator runtime before treating that as an app failure.

## App Store Materials

- `AppStore/metadata.md`
- `AppStore/review-notes.md`
- `AppStore/privacy-answers.md`
- `AppStore/screenshot-copy.md`
- `AppStore/pricing-strategy.md`
- `AppStore/launch-plan.md`
- `AppStore/export-compliance.md`
- `AppStore/archive-checklist.md`
- `AppStore/simulator-notes.md`

## Current Verification

- Simulator build: passed.
- Test build: passed.
- Unsigned generic iOS archive: passed.
- App icon: 1024x1024 RGB PNG, no alpha.
- Export compliance flag: `ITSAppUsesNonExemptEncryption = NO`.
