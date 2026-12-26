/*
 * cyd_colortest — what colour does the panel really show?
 *
 * Fills the 320x240 screen with eight vertical bars at exact RGB565 values,
 * left to right:
 *
 *     RED  GREEN  BLUE  WHITE  BLACK  YELLOW  MAGENTA  CYAN
 *
 * No palette, no image decoding — this isolates the display's colour order
 * (RGB vs BGR) and inversion from everything in the Picky pipeline.
 * Read the colours off the screen and compare with the list above:
 *   - red and blue swapped ................ BGR bit missing in MADCTL
 *   - every bar is its complement ......... inversion flag wrong (INVON/INVOFF)
 *   - both ................................ both of the above
 */

#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>

#define PANEL_ST7789 1
// #define PANEL_ILI9341 1

static const int8_t PIN_LCD_MOSI = 13;
static const int8_t PIN_LCD_SCLK = 14;
static const int8_t PIN_LCD_CS   = 15;
static const int8_t PIN_LCD_DC   = 2;
static const int8_t PIN_LCD_BL   = 21;

Adafruit_ST7789 display(PIN_LCD_CS, PIN_LCD_DC, PIN_LCD_MOSI, PIN_LCD_SCLK, -1);

static const uint16_t BARS[8] = {
    0xF800,  // red
    0x07E0,  // green
    0x001F,  // blue
    0xFFFF,  // white
    0x0000,  // black
    0xFFE0,  // yellow
    0xF81F,  // magenta
    0x07FF,  // cyan
};

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("Picky colortest: RED GREEN BLUE WHITE BLACK YELLOW MAGENTA CYAN");

  pinMode(PIN_LCD_BL, OUTPUT);
  digitalWrite(PIN_LCD_BL, HIGH);

  display.init(240, 320);
  display.sendCommand(ST77XX_INVOFF);  // CYD panel: inversion off = true colours
  display.setRotation(1);
  display.fillScreen(0x0000);

  const int w = 320 / 8;
  for (int i = 0; i < 8; i++) display.fillRect(i * w, 0, w, 240, BARS[i]);
  display.fillRect(0, 0, 320, 40, 0x0000);  // label strip
  display.setTextColor(0xFFFF);
  display.setTextSize(2);
  display.setCursor(6, 12);
  display.print("R G B W K Y M C");

  Serial.println("colortest ready");
}

void loop() {}
