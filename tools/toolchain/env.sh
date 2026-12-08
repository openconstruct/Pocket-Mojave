# source tools/toolchain/env.sh   (from anywhere; paths resolve relative to the repo)
N="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
T="$N/toolchain"
export NVAND="$N"
export ANDROID_HOME=$T/sdk ANDROID_SDK_ROOT=$T/sdk
export ANDROID_NDK_HOME=$T/sdk/ndk/27.2.12479018
export GRADLE_JAVA_HOME=$T/jdk21 GHIDRA_JAVA_HOME=$T/jdk25
export JAVA_HOME=$T/jdk21
export GHIDRA_HEADLESS=$T/ghidra_12.2_PUBLIC/support/analyzeHeadless
export PATH=$T/gradle-8.9/bin:$T/sdk/platform-tools:$T/sdk/cmdline-tools/latest/bin:$T/pyenv/bin:$JAVA_HOME/bin:$PATH
# Your own legal copy of the game (Steam install). Override before sourcing if it lives elsewhere.
export NV_GAME="${NV_GAME:-$HOME/.steam/debian-installation/steamapps/common/Fallout New Vegas}"
