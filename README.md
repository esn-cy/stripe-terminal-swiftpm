# Stripe Terminal (SwiftPM)

Lightweight Swift Package Manager manifest wrapper for [stripe/stripe-terminal-ios](https://github.com/stripe/stripe-terminal-ios) (`6.2.0`).

Points directly at Stripe's official `StripeTerminal.xcframework.zip` release artifact without cloning `stripe-terminal-ios`'s ~1.6 GB historical Git repository.

## Usage (Kotlin Multiplatform `swiftPMDependencies`)

```kotlin
swiftPMDependencies {
    iosMinimumDeploymentTarget.set("16.0")
    swiftPackage(
        url = "https://github.com/esn-cy/stripe-terminal-swiftpm",
        version = "6.2.0",
        products = listOf("StripeTerminal"),
    )
}
```
