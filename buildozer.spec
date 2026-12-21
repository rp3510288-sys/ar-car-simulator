[app]
title = AR Camera Car Simulator
package.name = arcar
package.domain = com.arcar
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,mp3
version = 0.1
requirements = python3,kivy
orientation = landscape
fullscreen = 1

android.permissions = CAMERA,VIBRATE
android.api = 33
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = True

[buildozer]
log_level = 2
warn_on_root = 1
