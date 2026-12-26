/*
 * cyd_hello — Picky on the ESP32-2432S028R "Cheap Yellow Display".
 *
 * Decodes the Picky .pix blob embedded as demo_pix.h with firmware/pixfmt.h
 * and blits it to the 320x240 landscape panel, scaled by the largest integer
 * factor that fits (160x120 -> 2x, full screen). Single-frame images are drawn
 * once; multi-frame animations honour the frame delay from the file.
 *
 * Panel: dual-USB CYD (CYD2USB) = ST7789. If your board has a single
 * micro-USB port it is the ILI9341 revision: swap the two PANEL defines.
 *
 *   arduino-cli compile -b esp32:esp32:esp32 firmware/cyd_hello
 *   arduino-cli upload  -p /dev/cu.usbserial-1110 \
 *       -b esp32:esp32:esp32:UploadSpeed=115200 firmware/cyd_hello
 */

#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <Adafruit_ILI9341.h>

#include "../pixfmt.h"
#include "demo_pix.h"

#define PANEL_ST7789 1
// #define PANEL_ILI9341 1

// Display wiring — fixed on the CYD PCB.
static const int8_t PIN_LCD_MOSI = 13;
static const int8_t PIN_LCD_SCLK = 14;
static const int8_t PIN_LCD_CS   = 15;
static const int8_t PIN_LCD_DC   = 2;
static const int8_t PIN_LCD_BL   = 21;

static int screenW = 320;  // set in setup() from the picture's orientation
static int screenH = 240;

#if defined(PANEL_ILI9341)
Adafruit_ILI9341 display(PIN_LCD_CS, PIN_LCD_DC, PIN_LCD_MOSI, PIN_LCD_SCLK, -1);
#else
Adafruit_ST7789 display(PIN_LCD_CS, PIN_LCD_DC, PIN_LCD_MOSI, PIN_LCD_SCLK, -1);
#endif

static const int MAX_FRAME_PIXELS = 160 * 120;   // fb[] capacity

static pix_t pix;
static uint16_t fb[MAX_FRAME_PIXELS];          // one decoded frame, RGB565
static uint16_t lineBuf[320];                  // one output scanline (320 px)
static int scaleFactor = 1;

static uint8_t frameIndex = 0;
static uint32_t lastFrameMs = 0;
static uint32_t lastBeatMs = 0;

static void drawScaledFrame(uint8_t idx) {
  if (pix_decode_frame(&pix, idx, fb) != PIX_OK) return;

  const int w = pix.width * scaleFactor;
  const int h = pix.height * scaleFactor;
  if (w > screenW || h > screenH || w > (int)(sizeof(lineBuf) / sizeof(lineBuf[0]))) return;

  // One scanline at a time: a 320x240 scaled buffer does not fit in static DRAM
  // next to the Wi-Fi stacks (linker: dram0_0_seg overflow), a row does.
  const int x0 = (screenW - w) / 2;
  const int y0 = (screenH - h) / 2;
  for (int y = 0; y < pix.height; y++) {
    for (int x = 0; x < pix.width; x++) {
      const uint16_t c = fb[y * pix.width + x];
      for (int dx = 0; dx < scaleFactor; dx++) lineBuf[x * scaleFactor + dx] = c;
    }
    for (int dy = 0; dy < scaleFactor; dy++) {
      display.drawRGBBitmap(x0, y0 + y * scaleFactor + dy, lineBuf, w, 1);
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(400);
  Serial.println();
  Serial.println("Picky cyd_hello: booting");

  pinMode(PIN_LCD_BL, OUTPUT);
  digitalWrite(PIN_LCD_BL, HIGH);

#if defined(PANEL_ILI9341)
  display.begin();
#else
  display.init(240, 320);
  // Adafruit_ST7789::init() sends INVON; the CYD's panel is NOT inverted, so
  // every colour came out as its negative (white background -> black, blue
  // body -> orange). Turn inversion back off: this is the only thing that was
  // wrong with the colours.
  display.sendCommand(ST77XX_INVOFF);
#endif
  display.setRotation(1);
  display.fillScreen(0x0000);

  Serial.printf("chip  %s rev %d\n", ESP.getChipModel(), ESP.getChipRevision());
  Serial.printf("flash %u KB\n", (unsigned)(ESP.getFlashChipSize() / 1024));
  Serial.printf("mac   %04X%08X\n", (unsigned)(ESP.getEfuseMac() >> 32), (unsigned)ESP.getEfuseMac());

  int rc = pix_parse(&pix, DEMO_PIX, DEMO_PIX_LEN);
  Serial.printf("pix_parse rc=%d\n", rc);
  if (rc != PIX_OK) {
    display.setTextColor(0xFFFF);
    display.setTextSize(2);
    display.setCursor(8, 48);
    display.print("bad .pix blob");
    Serial.println("ERROR: .pix blob did not parse");
    return;
  }

  Serial.printf("pix %ux%u, %u frames @ %u ms, %u colours\n",
                pix.width, pix.height, pix.frame_count,
                pix.frame_delay_ms, pix.palette_count);

  if ((uint32_t)pix.width * pix.height > (uint32_t)MAX_FRAME_PIXELS) {
    Serial.println("ERROR: frame larger than fb[] — raise MAX_FRAME_PIXELS");
    return;
  }

  // Orientation follows the picture: a tall image turns the panel upright
  // (240x320); a wide image keeps it sideways (320x240).
  if (pix.height > pix.width) {
    display.setRotation(0);
    screenW = 240;
    screenH = 320;
  } else {
    display.setRotation(1);
    screenW = 320;
    screenH = 240;
  }
  display.fillScreen(0x0000);
  Serial.printf("orientation %s, screen %dx%d\n",
                pix.height > pix.width ? "portrait" : "landscape", screenW, screenH);

  scaleFactor = min(screenW / pix.width, screenH / pix.height);
  if (scaleFactor < 1) scaleFactor = 1;
  Serial.printf("scale %dx -> %dx%d\n", scaleFactor, pix.width * scaleFactor, pix.height * scaleFactor);

  drawScaledFrame(0);
  lastFrameMs = millis();
  Serial.println("Picky ready");
}

void loop() {
  if (pix.frame_count == 0) {
    delay(1000);
    return;
  }

  const uint32_t now = millis();
  if (pix.frame_count > 1 && now - lastFrameMs >= pix.frame_delay_ms) {
    lastFrameMs = now;
    frameIndex = (frameIndex + 1) % pix.frame_count;
    drawScaledFrame(frameIndex);
  }

  if (now - lastBeatMs >= 3000) {
    lastBeatMs = now;
    Serial.printf("alive: frame %u/%u\n", frameIndex + 1, pix.frame_count);
  }
}
