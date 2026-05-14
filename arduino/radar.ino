// ═══════════════════════════════════════════════════════════════════
//  HUSSEIN Smart Radar Guard — Arduino Firmware
//  Hardware: Arduino Uno/Nano + HC-SR04 + SG90 Servo + LCD I2C + Buzzer
//
//  Wiring:
//    Servo Signal  → Pin 9
//    HC-SR04 TRIG  → Pin 10
//    HC-SR04 ECHO  → Pin 11
//    Buzzer (+)    → Pin 8
//    LCD SDA       → A4   (Uno) / Pin 20 (Mega)
//    LCD SCL       → A5   (Uno) / Pin 21 (Mega)
//    LCD I2C addr  → 0x27 (change to 0x3F if LCD blank)
// ═══════════════════════════════════════════════════════════════════

#include <Servo.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// ── Pins ─────────────────────────────────────────────────────────────
#define SERVO_PIN   9
#define TRIG_PIN    10
#define ECHO_PIN    11
#define BUZZER_PIN  8

// ── Hardware ──────────────────────────────────────────────────────────
Servo radarServo;
LiquidCrystal_I2C lcd(0x27, 16, 2);

// ── Sweep ─────────────────────────────────────────────────────────────
int  angle        = 0;
int  sweepDir     = 1;
const int STEP    = 2;          // degrees per move
const int STEP_MS = 25;         // ms between steps
unsigned long lastStepTime = 0;

// ── Sensor ────────────────────────────────────────────────────────────
long currentDist  = 400;        // cm

// ── Threat / Buzzer ───────────────────────────────────────────────────
String threat     = "SAFE";
bool   buzzerOn   = false;
unsigned long lastBuzzerToggle = 0;

// ── LCD ───────────────────────────────────────────────────────────────
unsigned long lastLcd = 0;
const int LCD_MS  = 300;

// ── Serial command buffer ─────────────────────────────────────────────
String cmdBuf     = "";

// ─────────────────────────────────────────────────────────────────────

long measureDist() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  long dur = pulseIn(ECHO_PIN, HIGH, 30000UL);   // 30 ms timeout ≈ 510 cm
  if (dur == 0) return 400;
  return constrain(dur * 17L / 1000L, 2, 400);   // dur*0.034/2 in cm
}

void handleBuzzer() {
  if (threat == "SAFE") {
    if (buzzerOn) { noTone(BUZZER_PIN); buzzerOn = false; }
    return;
  }
  unsigned int period = (threat == "CRITICAL") ? 60
                      : (threat == "DANGER")   ? 200
                                               : 600;   // WARNING
  unsigned long now = millis();
  if (now - lastBuzzerToggle >= period) {
    lastBuzzerToggle = now;
    if (buzzerOn) {
      noTone(BUZZER_PIN);
      buzzerOn = false;
    } else {
      int freq = (threat == "CRITICAL") ? 3000
               : (threat == "DANGER")   ? 2000 : 1200;
      tone(BUZZER_PIN, freq);
      buzzerOn = true;
    }
  }
}

void updateLCD() {
  unsigned long now = millis();
  if (now - lastLcd < LCD_MS) return;
  lastLcd = now;

  // Row 0 — angle + distance  (16 chars)
  char r0[17];
  snprintf(r0, sizeof(r0), "A:%-3d  D:%-4ldcm", angle, currentDist);
  lcd.setCursor(0, 0);
  lcd.print(r0);

  // Row 1 — name + threat status  (16 chars)
  const char* ts = (threat == "WARNING")  ? "WARN" :
                   (threat == "DANGER")   ? "DNGR" :
                   (threat == "CRITICAL") ? "CRIT" : "SAFE";
  char r1[17];
  snprintf(r1, sizeof(r1), "ENG.HUSSEIN %-4s", ts);
  lcd.setCursor(0, 1);
  lcd.print(r1);
}

void processCmd(String& cmd) {
  cmd.trim();
  if (cmd == "SAFE" || cmd == "WARNING" || cmd == "DANGER" || cmd == "CRITICAL") {
    threat = cmd;
  }
}

void readSerial() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') { processCmd(cmdBuf); cmdBuf = ""; }
    else if (c != '\r') { cmdBuf += c; }
  }
}

// ─────────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(9600);

  radarServo.attach(SERVO_PIN);
  radarServo.write(0);

  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0); lcd.print(" HUSSEIN RADAR ");
  lcd.setCursor(0, 1); lcd.print("  GUARD SYSTEM ");
  delay(2000);
  lcd.clear();
}

void loop() {
  readSerial();
  handleBuzzer();
  updateLCD();

  unsigned long now = millis();
  if (now - lastStepTime >= STEP_MS) {
    lastStepTime = now;

    radarServo.write(angle);
    currentDist = measureDist();

    // Stream reading to Python
    Serial.print(angle);
    Serial.print(',');
    Serial.println(currentDist);

    // Advance sweep
    angle += sweepDir * STEP;
    if (angle >= 180) { angle = 180; sweepDir = -1; }
    else if (angle <= 0) { angle = 0;  sweepDir =  1; }
  }
}
