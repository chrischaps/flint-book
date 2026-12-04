# Deploying to Android

Flint games can be packaged as Android APKs and run on physical devices. The engine uses the same wgpu/Vulkan rendering, Rhai scripting, and TOML scene format on mobile --- no code changes needed. Touch input, orthographic cameras, and 2D sprites work identically across desktop and Android.

This guide gets a game that plays on the desktop onto a phone as an APK. You need the Android SDK and NDK, the Rust Android target and `cargo-ndk`, set up as below.

## Prerequisites

### 1. Android SDK

Install via [Android Studio](https://developer.android.com/studio) or the standalone `sdkmanager`:

- **compileSdk**: API level 35
- **Build Tools**: 34.x
- **NDK**: latest version

### 2. Rust Android Target

```bash
rustup target add aarch64-linux-android
```

### 3. cargo-ndk

```bash
cargo install cargo-ndk
```

### 4. Environment Variables

```bash
export ANDROID_HOME=/path/to/android/sdk
export ANDROID_NDK_HOME=$ANDROID_HOME/ndk/<version>
```

## Building an APK

From the Flint engine root:

```bash
# Quick build + install to a connected device
./scripts/android-build.sh /path/to/your/game

# Or manual Gradle build
cd android
./gradlew assembleDebug -PgameDir=/path/to/your/game
```

The `-PgameDir` parameter points to your game project directory (the one containing scene files, schemas, scripts, etc.). Without it, both the script and Gradle take the directory above the engine, the layout a game with the engine at `engine/` has.

On Windows, `scripts\android-build.bat` runs the same script in Git for Windows' bash; there is one implementation. Without adb on PATH the script builds the APK and prints its path instead of installing it.

### What the Build Does

The Gradle build runs three tasks before it packages the APK, and one after:

1. **`cargoNdkBuild`** --- Cross-compiles the `flint-android` crate as a native shared library (`libflint_android.so`) for ARM64 (`arm64-v8a`) using `cargo ndk`. The library is placed in `app/src/main/jniLibs/`.

2. **`copyGameAssets`** --- Copies your game's assets into the APK:
   - Every `.toml` file in the game (scenes, `flint.toml`, `android.toml`, sprite and animation files), except under `engine/`, `target/`, `android/`, `build/` and `.git/`
   - Directories: `schemas/`, `scripts/`, `sprites/`, `textures/`, `models/`, `audio/`, `animations/`, `terrain/`, `fonts/`
   - Engine schemas are copied separately into `engine/schemas/`, and each package's manifest and `schemas/` into `engine/packages/`, so the packages' schemas come with the engine's as on desktop
   - Generates `asset_manifest.txt` listing every bundled file path

3. **`copyGameIcons`** --- Copies the launcher icons (`mipmap-*/ic_launcher.png`) from the folder the game's `android.toml` names as `icon_dir`. It does nothing when the key is absent.

4. **`copyApkToGame`** --- After the APK is assembled, copies it to `build/` in the game's folder, named after the app.

```mermaid
flowchart TB
    cmd["scripts/android-build.sh GAME_DIR<br/>or gradlew assembleDebug -PgameDir=GAME_DIR"]
    cmd --> t1["cargoNdkBuild<br/>cargo ndk builds flint-android<br/>for arm64-v8a"]
    cmd --> t2["copyGameAssets<br/>the game's files, the engine's schemas,<br/>each package's manifest and schemas"]
    cmd --> t3["copyGameIcons<br/>when android.toml names icon_dir"]
    t1 --> so["libflint_android.so"]
    t2 --> assets["the assets<br/>and asset_manifest.txt"]
    t3 --> icons["launcher icons"]
    so --> apk["the APK"]
    assets --> apk
    icons --> apk
    apk --> t4["copyApkToGame<br/>a copy in GAME_DIR/build/"]
    apk --> adb["adb install<br/>by the script, when adb is on PATH"]
    class cmd you
    class t1,t2,t3,t4 kernel
    class so,assets,icons,apk file
    class adb host
```

<p class="diagram-key"><span class="you">what you run</span><span class="kernel">the build's tasks</span><span class="file">what goes in the APK</span><span class="host">the device</span></p>

### Asset Manifest

Android's NDK `AAssetDir_getNextFileName()` only enumerates files within a directory --- it does not list subdirectories. To work around this, the Gradle build generates an `asset_manifest.txt` listing every relative file path. At runtime, the extractor reads this manifest and copies each file individually.

## How It Runs

When the APK launches:

1. **`android_main()`** initializes Android logging (visible in `logcat`)
2. **Asset extraction** copies all bundled files from the APK to internal storage so that `std::fs` code works unchanged --- no virtual filesystem needed
3. **Version marker** (`.asset_version`) prevents redundant extraction on subsequent launches
4. **Schema loading** goes through the same resolver as desktop: the `[project] schemas` list in your packed `flint.toml` (paths from the game root, so `["engine/schemas", "engine/schemas/examples", "schemas"]` works, since Gradle copies the engine's whole `schemas/` tree to `engine/schemas`). With no list it loads `engine/schemas` then `schemas`. Logcat prints the list it loaded and where it came from; a listed directory the APK doesn't hold is an error line naming it, and the game starts on the two packed ones
5. **Scene discovery** takes the `scene` the game's `android.toml` names. Without one it takes `scene.toml` at the game's root, and failing that the first `*.scene.toml` in the extracted assets, by sorted path (a `dev_profile.toml` in the app's files, used for profiling runs on a device, can name another)
6. **Player event loop** starts the game using the same `PlayerApp` as desktop, with Android surface integration

## Architecture Decisions

### Extract, Don't Abstract

Rather than building a virtual filesystem that intercepts all file reads, Flint extracts APK assets to internal storage at startup. This means every `std::fs::read_to_string()`, `image::open()`, `gltf::import()`, and Rhai script load works exactly as on desktop. The extraction happens once, takes a fraction of a second for typical game assets.

### GameActivity

Flint's activity is `FlintActivity`, a small Java class that extends Google's Jetpack `GameActivity` (`androidx.games:games-activity`, with `hasCode = "true"` in the manifest). It is the app's only Java: it hands the gamepad's trigger and right-stick axes to the Rust side, and everything else is Rust.

### GPU Limits

Mobile GPUs may not support desktop-default wgpu limits. The Android entry point uses `wgpu::Limits::downlevel_defaults()` as a base, then overrides `max_texture_dimension_2d` with the adapter's actual reported capability.

### Platform API Level

The minimum API level is 26 (Android 8.0), required for:
- **AAudio** --- the audio backend used by Kira
- **Vulkan** --- the graphics backend used by wgpu

## Surface Lifecycle

Android can pause and resume apps at any time. Flint handles this gracefully:

- **`suspended()`** --- drops the window and surface, preserves GPU device and all game state
- **`resumed()`** --- recreates the window and surface, continues rendering

The first `resumed()` call performs full initialization (GPU device, pipelines, scene loading). Subsequent calls only recreate the surface.

## Game Project Structure

A typical game project targeting Android:

```
my_game/
  scenes/
    main.scene.toml       # Entry scene (android.toml's scene, else the first .scene.toml found)
  schemas/
    components/           # Game-specific components
    archetypes/           # Game-specific archetypes
  scripts/
    player.rhai
    hud.rhai
  sprites/
    player_sheet.png
  animations/
    character.sprite.toml
  audio/
    music.ogg
  input.toml              # Touch + keyboard bindings
```

The build copies this structure into the APK (the folders and `.toml` files listed under [What the Build Does](#what-the-build-does)). Engine schemas are bundled separately, and the schema merge order (engine then game) is preserved.

## Testing on Desktop

Touch-zone bindings work on desktop via mouse emulation (enabled by default). Left-click-and-drag emulates a single finger touch, so you can test the full touch interaction model without a device.

```bash
# Test your touch-enabled game on desktop
flint play scenes/main.scene.toml
```

## Debugging

### Logcat

All `log::info!`, `log::warn!`, and `log::error!` calls from Rust appear in Android logcat with the tag `flint`:

```bash
adb logcat -s flint:*
```

### Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| Black screen on launch | Scene file not found in extracted assets | Check `asset_manifest.txt` includes your scene |
| Crash on surface creation | GPU doesn't support required features | Check `adb logcat` for wgpu errors; ensure Vulkan device |
| No audio | API level < 26 | AAudio requires Android 8.0+ |
| Touch not responding | `WindowEvent::Touch` not reaching input state | Verify `process_touch_*` calls in PlayerApp |

## Further Reading

- [Touch Input](../concepts/touch-input.md) --- touch zones, tap detection, and scripting API
- [2D Sprites](../concepts/sprites-2d.md) --- the rendering system for mobile-friendly 2D games
- [Building a Game Project](building-a-game-project.md) --- structuring a game that uses Flint as a subtree
