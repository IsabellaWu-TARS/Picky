# Picky Java uploader

The Java Swing desktop app opens a photo, center-crops and reduces it to a 48×64 pixel grid, shows the exact nearest-neighbour 240×320 preview, and sends little-endian RGB565 over USB serial.

## Setup and run

From the repository root, run `bash setup.sh` to download jSerialComm and ensure ESP32 Arduino support and the display library are installed. The setup script only prepares dependencies; `bash editor/run.sh` compiles the Java app when it launches.

Start the desktop app with:

```bash
bash editor/run.sh
```

To compile and run the app's protocol self-test without opening the window, use `bash editor/run.sh --self-test`.

Choose a photo and the ESP32 serial port, then click **Send to board**. Close Arduino IDE's Serial Monitor first; the board reboots when the serial port opens.

The Java app and firmware share the `PCK1` protocol: 16-byte little-endian header (magic, width, height, payload size, CRC32) followed by 48×64 RGB565 pixels. The firmware validates the complete frame, saves it to alternating ESP32 Preferences slots, then draws it to the display. Rebooting the board restores the last completed upload.

## Display configuration

`firmware/picky_serial/picky_serial.ino` targets the TPM408-2.8 ILI9341 display on the classic ESP32 SPI pins: MOSI 13, MISO 12, SCLK 14, CS 15, DC 2, and backlight 21. It scales every source pixel 5× to fill the 240×320 screen.
