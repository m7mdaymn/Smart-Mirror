#include <Wire.h>
#include <Adafruit_MLX90614.h>

// Create sensor object
Adafruit_MLX90614 mlx = Adafruit_MLX90614();

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 20); // SDA = 21, SCL = 20 for ESP32-S3

  if (!mlx.begin()) {
    Serial.println("Error connecting to MLX90614 sensor. Check wiring!");
    while (1);
  }
  Serial.println("MLX90614 Ready!");
}

void loop() {
  // Read object temperature
  float objectTemp = mlx.readObjectTempC();
  // Read ambient temperature
  float ambientTemp = mlx.readAmbientTempC();

  Serial.print("Object Temperature: ");
  Serial.print(objectTemp);
  Serial.println(" °C");

  Serial.print("Ambient Temperature: ");
  Serial.print(ambientTemp);
  Serial.println(" °C");

  Serial.println("-------------------------");
  delay(1000); // Update every 1 second
}
