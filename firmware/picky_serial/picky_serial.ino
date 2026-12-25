/*
 * USB photo receiver for the yellow TPM408-2.8 (classic ESP32/WROOM,
 * 240x320 ILI9341). Arduino IDE board: ESP32 Dev Module.
 *
 * Install Adafruit ILI9341 and Adafruit GFX Library.
 *
 * Wire format: "PCK1", width:u16, height:u16, payload_bytes:u32, crc32:u32,
 * followed by little-endian RGB565 pixels. All header fields are little-endian.
 */

#include <Adafruit_GFX.h>
#include <Adafruit_ILI9341.h>
#include <Preferences.h>
#include <SPI.h>
#include <string.h>

static const uint32_t SERIAL_BAUD = 115200;
static const uint16_t IMAGE_WIDTH = 48;
static const uint16_t IMAGE_HEIGHT = 64;
static const uint16_t SCALE = 5;
static const size_t IMAGE_BYTES = (size_t)IMAGE_WIDTH * IMAGE_HEIGHT * 2;
static const int8_t TFT_CS = 15;
static const int8_t TFT_DC = 2;
static const int8_t TFT_RST = -1;
static const int8_t TFT_MOSI = 13;
static const int8_t TFT_MISO = 12;
static const int8_t TFT_SCLK = 14;
static const int8_t TFT_BACKLIGHT = 21;

Adafruit_ILI9341 tft(&SPI, TFT_DC, TFT_CS, TFT_RST);
Preferences prefs;
static uint16_t framebuffer[IMAGE_WIDTH * IMAGE_HEIGHT];
static uint16_t scaledRows[240 * SCALE];

static void respondError(const char *reason)
{
  Serial.print("ERR:");
  Serial.println(reason);
}

static bool readExact(uint8_t *out, size_t count)
{
  size_t received = 0;
  uint32_t deadline = millis() + 5000;
  while (received < count) {
    if ((int32_t)(millis() - deadline) >= 0)
      return false;
    if (Serial.available())
      out[received++] = (uint8_t)Serial.read();
    else
      delay(1);
  }
  return true;
}

static uint16_t readU16(const uint8_t *p)
{
  return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static uint32_t readU32(const uint8_t *p)
{
  return (uint32_t)p[0] |
         ((uint32_t)p[1] << 8) |
         ((uint32_t)p[2] << 16) |
         ((uint32_t)p[3] << 24);
}

static uint32_t calculateCrc32(const uint8_t *data, size_t size)
{
  uint32_t crc = 0xffffffff;
  for (size_t i = 0; i < size; i++) {
    crc ^= data[i];
    for (uint8_t bit = 0; bit < 8; bit++)
      crc = (crc >> 1) ^ (0xedb88320 & -(crc & 1));
  }
  return crc ^ 0xffffffff;
}

static bool loadSavedImage()
{
  if (!prefs.begin("picky", true))
    return false;

  uint8_t active = prefs.getUChar("active", 0);
  if (active > 1) {
    prefs.end();
    return false;
  }

  const char *widthKey = active == 0 ? "w0" : "w1";
  const char *heightKey = active == 0 ? "h0" : "h1";
  const char *sizeKey = active == 0 ? "n0" : "n1";
  const char *imageKey = active == 0 ? "img0" : "img1";
  uint16_t width = prefs.getUShort(widthKey, 0);
  uint16_t height = prefs.getUShort(heightKey, 0);
  size_t size = prefs.getUInt(sizeKey, 0);
  bool valid = width == IMAGE_WIDTH && height == IMAGE_HEIGHT && size == IMAGE_BYTES &&
               prefs.getBytes(imageKey, framebuffer, size) == size;
  prefs.end();
  return valid;
}

static bool saveImage()
{
  if (!prefs.begin("picky", false))
    return false;

  uint8_t active = prefs.getUChar("active", 1);
  uint8_t next = active == 0 ? 1 : 0;
  const char *widthKey = next == 0 ? "w0" : "w1";
  const char *heightKey = next == 0 ? "h0" : "h1";
  const char *sizeKey = next == 0 ? "n0" : "n1";
  const char *imageKey = next == 0 ? "img0" : "img1";

  bool saved = prefs.putBytes(imageKey, framebuffer, IMAGE_BYTES) == IMAGE_BYTES &&
               prefs.putUShort(widthKey, IMAGE_WIDTH) == sizeof(uint16_t) &&
               prefs.putUShort(heightKey, IMAGE_HEIGHT) == sizeof(uint16_t) &&
               prefs.putUInt(sizeKey, IMAGE_BYTES) == sizeof(uint32_t);
  if (saved)
    saved = prefs.putUChar("active", next) == sizeof(uint8_t);
  prefs.end();
  return saved;
}

static void drawImage()
{
  for (uint16_t y = 0; y < IMAGE_HEIGHT; y++) {
    for (uint16_t x = 0; x < IMAGE_WIDTH; x++) {
      uint16_t color = framebuffer[y * IMAGE_WIDTH + x];
      for (uint16_t dy = 0; dy < SCALE; dy++) {
        uint16_t rowOffset = dy * 240 + x * SCALE;
        for (uint16_t dx = 0; dx < SCALE; dx++)
          scaledRows[rowOffset + dx] = color;
      }
    }
    tft.drawRGBBitmap(0, y * SCALE, scaledRows, 240, SCALE);
  }
}

void setup()
{
  Serial.begin(SERIAL_BAUD);
  pinMode(TFT_BACKLIGHT, OUTPUT);
  digitalWrite(TFT_BACKLIGHT, HIGH);
  SPI.begin(TFT_SCLK, TFT_MISO, TFT_MOSI, TFT_CS);
  tft.begin();
  tft.setRotation(0);
  tft.fillScreen(ILI9341_BLACK);

  if (loadSavedImage()) {
    drawImage();
  } else {
    tft.setTextColor(ILI9341_WHITE);
    tft.setTextSize(2);
    tft.setCursor(35, 145);
    tft.print("Picky ready");
  }
  Serial.println("READY");
}

void loop()
{
  if (!Serial.available())
    return;

  uint8_t firstByte = (uint8_t)Serial.read();
  if (firstByte == '?') {
    Serial.println("READY");
    return;
  }

  uint8_t header[16];
  header[0] = firstByte;
  if (!readExact(header + 1, sizeof(header) - 1)) {
    respondError("truncated header");
    return;
  }
  if (memcmp(header, "PCK1", 4) != 0) {
    respondError("bad magic");
    return;
  }

  uint16_t width = readU16(header + 4);
  uint16_t height = readU16(header + 6);
  uint32_t size = readU32(header + 8);
  uint32_t expectedCrc = readU32(header + 12);
  if (width != IMAGE_WIDTH || height != IMAGE_HEIGHT || size != IMAGE_BYTES) {
    respondError("invalid image dimensions");
    return;
  }

  if (!readExact((uint8_t *)framebuffer, IMAGE_BYTES)) {
    respondError("truncated image");
    return;
  }
  if (calculateCrc32((const uint8_t *)framebuffer, IMAGE_BYTES) != expectedCrc) {
    respondError("CRC mismatch");
    return;
  }
  if (!saveImage()) {
    respondError("could not save image");
    return;
  }

  drawImage();
  Serial.println("OK");
}
