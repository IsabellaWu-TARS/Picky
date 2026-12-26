#!/bin/bash
# Picky Picture — double-click me, pick a photo, see it on the keychain.
# Nothing to type. Plug the board in with the USB-A -> USB-C cable first.

set -u
cd "$(dirname "$0")" || exit 1
ROOT="$(pwd)"

say() { printf "\n\033[1;36m%s\033[0m\n" "$*"; }
fail() {
  printf "\n\033[1;31m%s\033[0m\n" "$*"
  if [ "${PICKY_NO_DIALOG:-0}" != "1" ]; then
    osascript -e "display dialog \"$1\" buttons {\"OK\"} default button 1 with icon caution with title \"Picky Picture\"" >/dev/null 2>&1
  fi
  exit 1
}

python3 -c "import PIL" 2>/dev/null || fail "The Python imaging library (Pillow) is missing. Run: python3 -m pip install pillow"
CLI="/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli"
[ -x "$CLI" ] || fail "Arduino IDE was not found in /Applications. Please install Arduino IDE 2."

# ---- 1. pick the photo ------------------------------------------------------
if [ $# -ge 1 ]; then
  PHOTO="$1"
else
  PHOTO="$(osascript <<'AS' 2>/dev/null
try
  POSIX path of (choose file with prompt "Pick a photo for your keychain" of type {"public.image"})
on error number -128
  return ""
end try
AS
)"
fi
[ -n "$PHOTO" ] || { echo "Cancelled."; exit 0; }

# ---- 2. background style ----------------------------------------------------
BG_MODE="${PICKY_BG:-}"
if [ -z "$BG_MODE" ]; then
  if [ "${PICKY_NO_DIALOG:-0}" = "1" ]; then
    BG_MODE="pink"
  else
    BG_MODE="$(osascript <<'AS' 2>/dev/null
try
  button returned of (display dialog "What should the background of your picture be?" buttons {"Flat pink", "Flat dark", "Keep photo"} default button "Flat pink" with title "Picky Picture")
on error number -128
  return ""
end try
AS
)" || true
  fi
fi
[ -n "$BG_MODE" ] || { echo "Cancelled."; exit 0; }

# ---- 3. is the board plugged in? -------------------------------------------
PORT="$(ls /dev/cu.usbserial-* /dev/cu.wchusbserial* /dev/cu.usbmodem* 2>/dev/null | head -1)"
[ -n "$PORT" ] || fail "I cannot see the board. Plug the USB-A to USB-C cable into your Mac and the board, wait 3 seconds, then double-click me again."

# ---- 4. photo -> pixels -----------------------------------------------------
say "1/4  Turning your photo into pixels..."
ARGS=(tools/photo2pix.py "$PHOTO" --orient auto --out out/keychain)
case "$BG_MODE" in
  *dark*) ARGS+=(--bg "#14141c") ;;
  *Keep*) ARGS+=(--keep-bg) ;;
  *)      ARGS+=(--bg "#eaa08f") ;;
esac
python3 "${ARGS[@]}" || fail "That picture could not be converted. Try a JPG or PNG photo."
cp -f out/keychain.png out/last-picture.png 2>/dev/null || true

# ---- 5. pack it for the board ----------------------------------------------
say "2/4  Packing it for the keychain..."
python3 - <<'PY' || fail "Packing failed. Ask Case to look at it."
data = open('out/keychain.pix', 'rb').read()
lines = [
    f"// Generated from out/keychain.pix ({len(data)} bytes) — made by Picky Picture.command",
    "// 160x120, 1 frame, 16 colours. Do not edit by hand.",
    "#pragma once",
    "#include <stdint.h>",
    f"static const uint32_t DEMO_PIX_LEN = {len(data)};",
    "static const uint8_t DEMO_PIX[] = {",
]
for i in range(0, len(data), 12):
    lines.append("  " + ", ".join(f"0x{b:02X}" for b in data[i:i+12]) + ",")
lines.append("};")
open('firmware/cyd_hello/demo_pix.h', 'w').write("\n".join(lines) + "\n")
PY

# ---- 6. build + send over USB ----------------------------------------------
say "3/4  Sending it to the board (about a minute)..."
BUILD="$ROOT/out/build"
mkdir -p "$BUILD"
if ! "$CLI" compile -b esp32:esp32:esp32 --build-path "$BUILD" firmware/cyd_hello > out/build.log 2>&1; then
  tail -4 out/build.log
  fail "Building the picture failed. The details are in out/build.log."
fi
if ! "$CLI" upload -p "$PORT" -b esp32:esp32:esp32:UploadSpeed=115200 --input-dir "$BUILD" > out/upload.log 2>&1; then
  tail -4 out/upload.log
  fail "The board did not answer. Unplug the cable, plug it back in, wait 3 seconds and try again."
fi

say "4/4  Done! Look at your keychain screen."
if [ "${PICKY_NO_DIALOG:-0}" != "1" ]; then
  osascript -e 'display dialog "Done! Your picture is on the keychain." buttons {"Nice"} default button 1 with title "Picky Picture"' >/dev/null 2>&1
fi
exit 0
