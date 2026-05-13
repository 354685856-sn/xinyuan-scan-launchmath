# Export Compliance

LaunchMath 1.0 does not implement encryption features.

It has no account system, no network client, no cloud sync, no user messaging, no authentication, no payment processing inside the app, and no third-party SDKs.

Recommended App Store Connect answer:

- Uses encryption: No

The Xcode target sets:

```text
ITSAppUsesNonExemptEncryption = NO
```
