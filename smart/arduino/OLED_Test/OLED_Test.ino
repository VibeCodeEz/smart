/*
 * OLED Display Test for Arduino Uno
 * Simple diagnostic test to check OLED power and I2C connection
 * Use this to verify your wiring before running the main system monitor
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define SCREEN_ADDRESS 0x3C

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

void setup() {
  Serial.begin(9600);
  
  // Wait for serial to initialize
  delay(1000);
  
  Serial.println("OLED Display Test Starting...");
  Serial.println("============================");
  
  // Test I2C bus
  Serial.println("1. Testing I2C bus...");
  Wire.begin();
  
  // Scan for I2C devices
  Serial.println("2. Scanning for I2C devices...");
  scanI2C();
  
  // Try to initialize OLED
  Serial.println("3. Initializing OLED display...");
  
  if(!display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {
    Serial.println("❌ OLED initialization FAILED!");
    Serial.println("Check connections:");
    Serial.println("  VCC -> 5V");
    Serial.println("  GND -> GND");
    Serial.println("  SDA -> A4");
    Serial.println("  SCL -> A5");
    
    // Blink LED to indicate error
    while(1) {
      digitalWrite(LED_BUILTIN, HIGH);
      delay(200);
      digitalWrite(LED_BUILTIN, LOW);
      delay(200);
    }
  }
  
  Serial.println("✅ OLED initialization SUCCESS!");
  
  // Clear the buffer
  display.clearDisplay();
  
  // Test display with text
  Serial.println("4. Testing display output...");
  testDisplay();
}

void loop() {
  // Cycle through different test patterns
  testDisplay();
  delay(2000);
  
  testBars();
  delay(2000);
  
  testAnimation();
  delay(2000);
}

void scanI2C() {
  byte error, address;
  int deviceCount = 0;
  
  for(address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    error = Wire.endTransmission();
    
    if (error == 0) {
      Serial.print("I2C device found at address 0x");
      if (address < 16) Serial.print("0");
      Serial.print(address, HEX);
      Serial.println(" !");
      deviceCount++;
      
      if(address == 0x3C) {
        Serial.println("  → This is likely your OLED display!");
      }
    }
  }
  
  if (deviceCount == 0) {
    Serial.println("❌ No I2C devices found!");
    Serial.println("Check wiring: SDA->A4, SCL->A5");
  } else {
    Serial.print("✅ Found ");
    Serial.print(deviceCount);
    Serial.println(" I2C device(s)");
  }
  
  Serial.println();
}

void testDisplay() {
  display.clearDisplay();
  
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0,0);
  display.println("OLED Test SUCCESS!");
  
  display.setTextSize(2);
  display.setCursor(0,20);
  display.println("Arduino");
  display.println("System");
  
  display.setTextSize(1);
  display.setCursor(0,56);
  display.print("Time: ");
  display.print(millis() / 1000);
  display.print("s");
  
  display.display();
  
  Serial.println("Display test pattern shown");
}

void testBars() {
  display.clearDisplay();
  
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0,0);
  display.println("Testing Bars:");
  
  // Draw test bars
  for(int i = 0; i < 4; i++) {
    int y = 15 + (i * 12);
    int width = (i + 1) * 25;
    
    display.drawRect(10, y, 100, 8, SSD1306_WHITE);
    display.fillRect(11, y + 1, width, 6, SSD1306_WHITE);
    
    display.setCursor(0, y);
    display.print(i + 1);
  }
  
  display.display();
  Serial.println("Bar test pattern shown");
}

void testAnimation() {
  for(int frame = 0; frame < 8; frame++) {
    display.clearDisplay();
    
    display.setTextSize(2);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(20,20);
    display.print("READY");
    
    // Animated dots
    display.setTextSize(1);
    display.setCursor(40, 45);
    for(int i = 0; i <= frame % 4; i++) {
      display.print(".");
    }
    
    display.display();
    delay(200);
  }
  
  Serial.println("Animation test completed");
}