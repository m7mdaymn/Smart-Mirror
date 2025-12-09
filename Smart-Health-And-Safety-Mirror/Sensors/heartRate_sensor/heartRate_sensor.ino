#include <Wire.h>
#include "MAX30105.h"
#include "heartRate.h"

MAX30105 sensor;

unsigned long lastBeatTime = 0;     
int heartRate    = 0;     
int lastValidHR  = 75;    

// ----------------- Functions to estimate BP -----------------
// These are approximate estimations based on heart rate
// ----------------- Functions to estimate BP (more accurate approximation) -----------------
int estimateSystolic(int hr) {
  // Base values for an average adult
  int baseHR = 75;
  int baseSys = 120;
  int delta = hr - baseHR;
  int sys = baseSys + (delta * 5 / 10); // every 10 BPM ≈ +5 mmHg
  return sys;
}

int estimateDiastolic(int hr) {
  int baseHR = 75;
  int baseDia = 80;
  int delta = hr - baseHR;
  int dia = baseDia + (delta * 3 / 10); // every 10 BPM ≈ +3 mmHg
  return dia;
}

// ------------------------------------------------------------

void setup() {
  Serial.begin(115200);
  while (!Serial) delay(10); // Wait for Serial Monitor

  // Initialize I2C for ESP32-S3
  Wire.begin(21, 20); 
  Wire.setClock(400000);    

  // Initialize MAX30102 sensor
  if (!sensor.begin(Wire, I2C_SPEED_FAST)) {
    Serial.println(F("ERROR: MAX30102 not found! Check wiring."));
    while (true) delay(100);
  }

  // Sensor setup: measures heart rate via red LED
  sensor.setup(0xFF, 8, 2, 800, 411, 16384);
  sensor.setPulseAmplitudeRed(0xFF);
  sensor.setPulseAmplitudeIR(0xFF);

  Serial.println(F("MAX30102 initialized! Place your finger on the sensor."));
  Serial.println(F("This program measures Heart Rate and estimates Blood Pressure."));
}

void loop() {
  // Wait for finger on sensor
  while (sensor.getIR() < 50000) {
    Serial.println(F("No finger detected - place finger firmly..."));
    delay(1500);
    lastValidHR = 75; 
  }

  Serial.println(F("\nFinger detected! Measuring heart rate and estimates Blood Pressure...\n"));

  unsigned long startTime = millis();
  long beatIntervals[25] = {0};
  uint8_t validBeatCount = 0;
  lastBeatTime = 0;

  // Measure heartbeats for ~9 seconds
  while (millis() - startTime < 9000) {
    long irValue = sensor.getIR();

    if (checkForBeat(irValue)) {
      unsigned long now = millis();

      if (lastBeatTime != 0) {
        long interval = now - lastBeatTime;
        if (interval >= 300 && interval <= 1500) {
          if (validBeatCount < 25) beatIntervals[validBeatCount++] = interval;
        }
      }
      lastBeatTime = now;
    }

    sensor.nextSample();
  }

  // Calculate average heart rate
  if (validBeatCount >= 2) {
    long sum = 0;
    for (uint8_t i = 0; i < validBeatCount; i++) sum += beatIntervals[i];
    long avgInterval = sum / validBeatCount;

    heartRate = 60000 / avgInterval;
    lastValidHR = heartRate;

    // Estimate blood pressure from heart rate
    int sys = estimateSystolic(heartRate);
    int dia = estimateDiastolic(heartRate);

    Serial.printf("Heart Rate : %d BPM\n", heartRate);
    Serial.printf("Estimated Blood Pressure: %d/%d mmHg\n", sys, dia);

  } else {
    // Fallback if signal is weak
    Serial.printf("Heart Rate : %d BPM (last valid)\n", lastValidHR);
    int sys = estimateSystolic(lastValidHR);
    int dia = estimateDiastolic(lastValidHR);
    Serial.printf("Estimated BP: %d/%d mmHg\n", sys, dia);
    Serial.println(F("Poor signal - try repositioning finger."));
  }

  Serial.println(F("\n-----------------------------\n"));
  delay(6000);
}
