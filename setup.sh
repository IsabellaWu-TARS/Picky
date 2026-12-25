#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "== Picky dependency setup =="

JAVA_BIN="$(command -v java || true)"
JAVAC_BIN="$(command -v javac || true)"
ARDUINO_CLI_BIN="$(command -v arduino-cli || true)"
WINDOWS_JAVA=false
WINDOWS_ARDUINO=false

if grep -qi microsoft /proc/version 2>/dev/null && command -v powershell.exe >/dev/null 2>&1; then
  if [[ -z "$JAVA_BIN" || -z "$JAVAC_BIN" ]] &&
     powershell.exe -NoProfile -NonInteractive -Command \
       'if ((Get-Command java -ErrorAction SilentlyContinue) -and (Get-Command javac -ErrorAction SilentlyContinue)) { exit 0 } else { exit 1 }' \
       >/dev/null 2>&1; then
    JAVA_BIN=powershell.exe
    JAVAC_BIN=powershell.exe
    WINDOWS_JAVA=true
  fi
  if [[ -z "$ARDUINO_CLI_BIN" ]] &&
     powershell.exe -NoProfile -NonInteractive -Command \
       'if (Get-Command arduino-cli -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }' \
       >/dev/null 2>&1; then
    ARDUINO_CLI_BIN=powershell.exe
    WINDOWS_ARDUINO=true
  fi
fi

for entry in "java:$JAVA_BIN" "javac:$JAVAC_BIN" "curl:$(command -v curl || true)" "arduino-cli:$ARDUINO_CLI_BIN"; do
  if [[ -z "${entry#*:}" ]]; then
    echo "Error: '${entry%%:*}' is required. Install a JDK (11+), curl, and Arduino CLI." >&2
    exit 1
  fi
done

requirements=()
for file in requirements.txt tools/requirements.txt; do
  if [[ -f "$file" ]]; then
    requirements+=("$file")
  fi
done

if [[ ${#requirements[@]} -gt 0 ]]; then
  PYTHON_BIN="$(command -v python3 || command -v python || true)"
  if [[ -z "$PYTHON_BIN" ]]; then
    echo "Error: Python 3 is required by the project requirements files." >&2
    exit 1
  fi
  if [[ ! -x .venv/Scripts/python.exe && ! -x .venv/bin/python ]]; then
    echo "Creating Python virtual environment..."
    "$PYTHON_BIN" -m venv .venv
  fi

  if [[ -x .venv/Scripts/python.exe ]]; then
    VENV_PYTHON=.venv/Scripts/python.exe
  else
    VENV_PYTHON=.venv/bin/python
  fi
  for file in "${requirements[@]}"; do
    echo "Installing Python packages from $file..."
    "$VENV_PYTHON" -m pip install -r "$file"
  done
else
  echo "No Python requirements files found; Python tools use the standard library."
fi

mkdir -p editor/deps
SERIAL_JAR=editor/deps/jSerialComm-2.11.0.jar
if [[ ! -s "$SERIAL_JAR" ]]; then
  echo "Downloading jSerialComm..."
  curl --fail --location --silent --show-error \
    "https://repo.maven.apache.org/maven2/com/fazecast/jSerialComm/2.11.0/jSerialComm-2.11.0.jar" \
    --output "$SERIAL_JAR"
fi

echo "Checking ESP32 board support and display library..."
if [[ "$WINDOWS_ARDUINO" == true ]]; then
  powershell.exe -NoProfile -NonInteractive -Command \
    '$cores = & arduino-cli core list; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; if (-not ($cores -match "esp32:esp32")) { & arduino-cli core update-index; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & arduino-cli core install esp32:esp32; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }; $libs = & arduino-cli lib list; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; if (-not ($libs -match "Adafruit ILI9341")) { & arduino-cli lib install "Adafruit ILI9341"; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE } }; exit 0'
else
  if ! "$ARDUINO_CLI_BIN" core list | grep -q 'esp32:esp32'; then
    "$ARDUINO_CLI_BIN" core update-index
    "$ARDUINO_CLI_BIN" core install esp32:esp32
  fi
  if ! "$ARDUINO_CLI_BIN" lib list | grep -q 'Adafruit ILI9341'; then
    "$ARDUINO_CLI_BIN" lib install "Adafruit ILI9341"
  fi
fi

echo
echo "Dependencies are ready."
echo "Run the Java uploader with: bash editor/run.sh"
echo "Flash firmware with: arduino-cli upload -p <PORT> --fqbn esp32:esp32:esp32 firmware/picky_serial"
