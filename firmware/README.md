# Firmware

`picky_serial/picky_serial.ino` is the USB serial photo receiver for the **classic ESP32 / ESP32-WROOM TPM408-2.8**, selected as **ESP32 Dev Module** in Arduino IDE. The display is driven with Adafruit ILI9341 and Adafruit GFX.

## Setup and flash

Run `bash setup.sh` from the repository root to install the ESP32 Arduino core and required display libraries. The script prepares dependencies only; it does not compile or flash firmware.

To flash with Arduino CLI:

```bash
arduino-cli upload -p <PORT> --fqbn esp32:esp32:esp32 firmware/picky_serial
```

The sketch uses the common TPM408/ESP32-2432S028 SPI wiring: ILI9341 CS 15, DC 2, MOSI 13, MISO 12, SCLK 14, backlight 21, no separate reset pin. The touchscreen is not required by this demo.

## Transfer and display

The device accepts the `PCK1` framing documented in [`../editor/README.md`](../editor/README.md). It checks dimensions, payload length and CRC32 before saving. Two Preferences image slots keep the previous complete upload intact if a write fails. On boot, the last completed image is loaded and displayed. A 48×64 frame is enlarged 5× with nearest-neighbour scaling to cover the 240×320 panel.

The host-side `.pix` decoder in `pixfmt.h` remains available for the indexed animation format; the photo demo sends raw RGB565 instead.
