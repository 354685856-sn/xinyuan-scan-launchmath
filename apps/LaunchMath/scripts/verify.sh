#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
PROJECT="$ROOT_DIR/apps/LaunchMath/LaunchMath.xcodeproj"
SCHEME="LaunchMath"

xcodebuild \
  -project "$PROJECT" \
  -scheme "$SCHEME" \
  -destination 'generic/platform=iOS Simulator' \
  build

xcodebuild \
  build-for-testing \
  -project "$PROJECT" \
  -scheme "$SCHEME" \
  -destination 'generic/platform=iOS Simulator'

xcodebuild \
  archive \
  -project "$PROJECT" \
  -scheme "$SCHEME" \
  -destination 'generic/platform=iOS' \
  -archivePath "$ROOT_DIR/build/LaunchMath.xcarchive" \
  CODE_SIGNING_ALLOWED=NO

/usr/libexec/PlistBuddy \
  -c 'Print :CFBundleIdentifier' \
  "$ROOT_DIR/build/LaunchMath.xcarchive/Products/Applications/LaunchMath.app/Info.plist"

/usr/libexec/PlistBuddy \
  -c 'Print :ITSAppUsesNonExemptEncryption' \
  "$ROOT_DIR/build/LaunchMath.xcarchive/Products/Applications/LaunchMath.app/Info.plist"
