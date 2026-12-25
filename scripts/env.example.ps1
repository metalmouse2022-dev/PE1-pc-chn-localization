# Environment template for PE1 Android ARM64 builds (NO REAL SECRETS!)
# Copy to a private local script or export in your shell session before running build_android_apk.ps1.

# Root directory containing jdk-17*, sdk/, gradle-8.7/, gradle_cache/, cmake/
$env:ANDROID_TOOLCHAIN = "X:\path\to\android_toolchain"

# Optional: override Android SDK / Java / Gradle locations
# $env:JAVA_HOME = "$env:ANDROID_TOOLCHAIN\jdk-17"
# $env:ANDROID_HOME = "$env:ANDROID_TOOLCHAIN\sdk"
# $env:GRADLE_USER_HOME = "$env:ANDROID_TOOLCHAIN\gradle_cache"

# Optional: path to your local upstream parasite-eve-pc checkout (with patches applied)
# $env:PE1_REPO_ROOT = "X:\path\to\parasite-eve-pc"

# Release signing (keep your PKCS12 keystore strictly outside any Git repo!)
$env:PE_ANDROID_KEYSTORE = "X:\path\to\private-keystore\your-release-key.p12"
$env:PE_ANDROID_KEYSTORE_PASSWORD = "CHANGE_ME"
$env:PE_ANDROID_KEY_ALIAS = "pe1"
