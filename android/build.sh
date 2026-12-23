#!/bin/sh
# builds classes.dex from src/ ; needs a JDK and the Android SDK (ANDROID_HOME)
set -e
cd "$(dirname "$0")"
BT=$(ls -d "$ANDROID_HOME"/build-tools/* | tail -1); PF=$(ls -d "$ANDROID_HOME"/platforms/android-35)
rm -rf obj; mkdir obj
javac -encoding UTF-8 --release 11 -Xlint:-options -cp "$PF/android.jar" -d obj src/abhebrew/*.java
java -cp "$BT/lib/d8.jar" com.android.tools.r8.D8 --release --min-api 32 --lib "$PF/android.jar" --output . obj/abhebrew/*.class
rm -rf obj; ls -l classes.dex
