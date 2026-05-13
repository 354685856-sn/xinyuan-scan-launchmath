# Archive Checklist

## Xcode Project

- Open `apps/LaunchMath/LaunchMath.xcodeproj`.
- Select the `LaunchMath` target.
- Set Team to the paid Apple Developer account.
- Confirm bundle identifier: `com.xinyuan.launchmath`.
- Confirm version: `1.0`.
- Confirm build number: `1`.
- Confirm category: Finance.

## App Store Connect

- Create a new app named `LaunchMath`.
- Platform: iOS.
- Bundle ID: `com.xinyuan.launchmath`.
- SKU suggestion: `launchmath-ios-001`.
- Pricing: start at USD 4.99 unless App Store Connect market comparison suggests USD 9.99.

## Required Store Content

- App name: `LaunchMath`
- Subtitle: `Paid app break-even planner`
- Description: use `metadata.md`.
- Keywords: use `metadata.md`.
- Privacy answers: use `privacy-answers.md`.
- Review notes: use `review-notes.md`.
- Screenshots: follow `screenshot-copy.md`.

## Local Verification

```sh
xcodebuild -project apps/LaunchMath/LaunchMath.xcodeproj -scheme LaunchMath -destination 'generic/platform=iOS Simulator' build
xcodebuild build-for-testing -project apps/LaunchMath/LaunchMath.xcodeproj -scheme LaunchMath -destination 'generic/platform=iOS Simulator'
```

## Archive

After Team is set:

```sh
xcodebuild archive \
  -project apps/LaunchMath/LaunchMath.xcodeproj \
  -scheme LaunchMath \
  -destination 'generic/platform=iOS' \
  -archivePath build/LaunchMath.xcarchive
```

Upload the archive from Xcode Organizer first. Command-line upload can be added later after App Store Connect API credentials are intentionally configured.
