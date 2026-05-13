# Simulator Notes

On 2026-05-13, the LaunchMath app build and test build succeeded, and an unsigned iOS archive also succeeded.

`xcodebuild test` did not complete because the local simulator runtime failed during install/launch:

```text
CoreSimulator.SimError Code=405
Invalid device state
Mach error -308 - server died
```

A manual boot attempt for iPhone 17 also stalled at:

```text
Waiting on BackBoard
```

This should be treated as a local CoreSimulator runtime issue, not a Swift compile failure.

Useful recovery commands:

```sh
xcrun simctl shutdown all
xcrun simctl erase all
killall Simulator
sudo killall -9 com.apple.CoreSimulator.CoreSimulatorService
```

After recovery, try:

```sh
xcodebuild test \
  -project apps/LaunchMath/LaunchMath.xcodeproj \
  -scheme LaunchMath \
  -destination 'platform=iOS Simulator,name=iPhone 17'
```
