#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

SERIAL_JAR="editor/deps/jSerialComm-2.11.0.jar"
if [[ ! -s "$SERIAL_JAR" ]]; then
  echo "Run bash setup.sh first." >&2
  exit 1
fi

JAVA_BIN="$(command -v java || true)"
JAVAC_BIN="$(command -v javac || true)"
WINDOWS_JAVA=false
if [[ -z "$JAVA_BIN" || -z "$JAVAC_BIN" ]] && grep -qi microsoft /proc/version 2>/dev/null &&
   command -v powershell.exe >/dev/null 2>&1 &&
   powershell.exe -NoProfile -NonInteractive -Command \
     'if ((Get-Command java -ErrorAction SilentlyContinue) -and (Get-Command javac -ErrorAction SilentlyContinue)) { exit 0 } else { exit 1 }' \
     >/dev/null 2>&1; then
  JAVA_BIN=powershell.exe
  JAVAC_BIN=powershell.exe
  WINDOWS_JAVA=true
fi
if [[ ( -z "$JAVA_BIN" || -z "$JAVAC_BIN" ) && "$WINDOWS_JAVA" != true ]]; then
  echo "Error: A JDK (11+) is not installed." >&2
  exit 1
fi

mkdir -p editor/build/classes
if [[ "$WINDOWS_JAVA" == true ]]; then
  if [[ "${1:-}" == "--self-test" ]]; then
    exec powershell.exe -NoProfile -NonInteractive -Command \
      '& javac -encoding UTF-8 -cp "editor/deps/jSerialComm-2.11.0.jar" -d "editor/build/classes" "editor/src/main/java/picky/PickyUploader.java"; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & java -cp "editor/build/classes;editor/deps/jSerialComm-2.11.0.jar" picky.PickyUploader --self-test; exit $LASTEXITCODE'
  fi
  exec powershell.exe -NoProfile -NonInteractive -Command \
    '& javac -encoding UTF-8 -cp "editor/deps/jSerialComm-2.11.0.jar" -d "editor/build/classes" "editor/src/main/java/picky/PickyUploader.java"; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & java -cp "editor/build/classes;editor/deps/jSerialComm-2.11.0.jar" picky.PickyUploader; exit $LASTEXITCODE'
else
  case "${OSTYPE:-}" in
    msys*|cygwin*) CLASS_PATH="editor/build/classes;$SERIAL_JAR" ;;
    *) CLASS_PATH="editor/build/classes:$SERIAL_JAR" ;;
  esac
  "$JAVAC_BIN" -encoding UTF-8 -cp "$SERIAL_JAR" -d editor/build/classes \
    editor/src/main/java/picky/PickyUploader.java
  exec "$JAVA_BIN" -cp "$CLASS_PATH" picky.PickyUploader "$@"
fi
