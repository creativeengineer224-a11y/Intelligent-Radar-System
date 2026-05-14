#include <Servo.h>

#define SERVO_PIN 6
#define BUZZER_PIN 7
#define PIR_PIN 8
#define TRIG_PIN 9
#define ECHO_PIN 10

Servo radarServo;

long getDistance() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);

  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  long duration = pulseIn(ECHO_PIN, HIGH, 30000);

  if (duration == 0) return 999;

  long distance = duration * 0.034 / 2;

  if (distance < 2 || distance > 400) return 999;

  return distance;
}

String getStatus(long distance, int pir) {
  if (pir == 0) return "NO_MOTION";
  if (distance == 999) return "NO_TARGET";
  if (distance > 100) return "SAFE";
  if (distance > 50) return "WARNING";
  return "DANGER";
}

void handleBuzzer(String status) {
  if (status == "WARNING") {
    tone(BUZZER_PIN, 1000);
    delay(60);
    noTone(BUZZER_PIN);
  }
  else if (status == "DANGER") {
    tone(BUZZER_PIN, 1500);
    delay(70);
    tone(BUZZER_PIN, 800);
    delay(70);
    noTone(BUZZER_PIN);
  }
  else {
    noTone(BUZZER_PIN);
  }
}

void sendSerial(int angle, long distance, int pir, String status) {
  Serial.print(angle);
  Serial.print(",");
  Serial.print(distance);
  Serial.print(",");
  Serial.print(pir);
  Serial.print(",");
  Serial.println(status);
}

void scanStep(int angle) {
  radarServo.write(angle);
  delay(25);

  long distance = getDistance();
  int pir = digitalRead(PIR_PIN);

  String status = getStatus(distance, pir);

  sendSerial(angle, distance, pir, status);
  handleBuzzer(status);
}

void setup() {
  Serial.begin(9600);

  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(PIR_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  radarServo.attach(SERVO_PIN);
}

void loop() {
  for (int angle = 0; angle <= 180; angle += 2) {
    scanStep(angle);
  }

  for (int angle = 180; angle >= 0; angle -= 2) {
    scanStep(angle);
  }
} 
