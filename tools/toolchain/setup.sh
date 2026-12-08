#!/usr/bin/env bash
# Download and unpack the build toolchain into ./toolchain (git-ignored, ~7 GB).
# Debian packages needed first: curl unzip wine python3-venv
set -euo pipefail
N="$(cd "$(dirname "$0")/../.." && pwd)"; T="$N/toolchain"
mkdir -p "$T/dl"; cd "$T/dl"
get(){ [ -f "$2" ] || curl -fL --retry 3 -o "$2" "$1"; }
get "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_x64_linux_hotspot_21.0.13.1_2.tar.gz" jdk21.tgz
get "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.5.1%2B2/OpenJDK25U-jdk_x64_linux_hotspot_25.0.5.1_2.tar.gz" jdk25.tgz
get "https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip" ghidra.zip
get "https://services.gradle.org/distributions/gradle-8.9-bin.zip" gradle.zip
get "https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip" cmdtools.zip
get "https://github.com/atom0s/Steamless/releases/download/v3.1.0.5/Steamless.v3.1.0.5.-.by.atom0s.zip" steamless.zip
cd "$T"
[ -d jdk21 ] || { mkdir jdk21 && tar -xzf dl/jdk21.tgz -C jdk21 --strip-components=1; }
[ -d jdk25 ] || { mkdir jdk25 && tar -xzf dl/jdk25.tgz -C jdk25 --strip-components=1; }
[ -d ghidra_12.2_PUBLIC ] || unzip -q dl/ghidra.zip
[ -d gradle-8.9 ] || unzip -q dl/gradle.zip
[ -d steamless ] || unzip -q dl/steamless.zip -d steamless
if [ ! -d sdk/cmdline-tools/latest ]; then
    mkdir -p sdk/cmdline-tools && unzip -q dl/cmdtools.zip -d sdk/cmdline-tools && mv sdk/cmdline-tools/cmdline-tools sdk/cmdline-tools/latest
fi
export JAVA_HOME=$T/jdk21
yes | sdk/cmdline-tools/latest/bin/sdkmanager --sdk_root="$T/sdk" --licenses >/dev/null
sdk/cmdline-tools/latest/bin/sdkmanager --sdk_root="$T/sdk" \
    "platform-tools" "platforms;android-35" "build-tools;34.0.0" "ndk;27.2.12479018" "cmake;3.22.1"
[ -d pyenv ] || python3 -m venv pyenv
pyenv/bin/pip install -q -r "$N/Impulse-FONV/requirements.txt" -r "$N/tools/requirements.txt"
# Steamless runs under wine with wine-mono in a private prefix (created on first use):
#   WINEPREFIX=$T/wineprefix wine msiexec /i wine-mono.msi   (download wine-mono 9.x into dl/ first)
echo "Toolchain ready. source tools/toolchain/env.sh"
