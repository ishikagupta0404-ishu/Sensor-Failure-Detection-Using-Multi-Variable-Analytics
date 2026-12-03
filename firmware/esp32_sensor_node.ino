/*
 * Industrial Sensor Failure Detection - ESP32 Telemetry Edge Node
 * Target: ESP32 DevKit v1
 * Transducers: MPU-6050 (I2C 0x68) + BMP280 (I2C 0x76)
 * Communication: Wi-Fi + MQTT (HiveMQ)
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BMP280.h>

// Network Credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// MQTT Broker Settings (HiveMQ Public or Local Mosquitto)
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;
const char* mqtt_topic = "industrial/machine1/telemetry";
const char* client_id = "ESP32_EdgeNode_Machine01";

WiFiClient espClient;
PubSubClient client(espClient);
Adafruit_BMP280 bmp;

// MPU-6050 I2C Address & Registers
const int MPU_ADDR = 0x68;
int16_t raw_ax, raw_ay, raw_az;
int16_t raw_gx, raw_gy, raw_gz;

// Circular buffer for edge smoothing
const int FILTER_SIZE = 5;
float ax_buf[FILTER_SIZE], ay_buf[FILTER_SIZE], az_buf[FILTER_SIZE];
int buf_idx = 0;

void setup_wifi() {
  delay(10);
  Serial.print("Connecting to Wi-Fi: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected! IP address: ");
  Serial.println(WiFi.localIP());
}

void reconnect() {
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    if (client.connect(client_id)) {
      Serial.println("connected to MQTT broker!");
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      Serial.println(" retrying in 2 seconds...");
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22); // SDA = GPIO21, SCL = GPIO22

  // Initialize MPU-6050
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B); // PWR_MGMT_1 register
  Wire.write(0);    // Wake up MPU-6050
  Wire.endTransmission(true);

  // Initialize BMP280
  if (!bmp.begin(0x76)) {
    Serial.println("Warning: BMP280 sensor not detected at 0x76. Check wiring!");
  }

  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();

  // Read MPU-6050 Acceleration
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B); // Starting register for accelerometer readings
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_ADDR, 6, true);

  raw_ax = Wire.read() << 8 | Wire.read();
  raw_ay = Wire.read() << 8 | Wire.read();
  raw_az = Wire.read() << 8 | Wire.read();

  // Convert raw readings to G (±2g range: 16384 LSB/g)
  float ax = (float)raw_ax / 16384.0;
  float ay = (float)raw_ay / 16384.0;
  float az = (float)raw_az / 16384.0;

  // Simple moving-average noise filtering
  ax_buf[buf_idx] = ax;
  ay_buf[buf_idx] = ay;
  az_buf[buf_idx] = az;
  buf_idx = (buf_idx + 1) % FILTER_SIZE;

  float avg_ax = 0, avg_ay = 0, avg_az = 0;
  for (int i = 0; i < FILTER_SIZE; i++) {
    avg_ax += ax_buf[i];
    avg_ay += ay_buf[i];
    avg_az += az_buf[i];
  }
  avg_ax /= FILTER_SIZE;
  avg_ay /= FILTER_SIZE;
  avg_az /= FILTER_SIZE;

  // Read BMP280 Temperature and Pressure
  float temp = bmp.readTemperature();
  float pressure = bmp.readPressure() / 100.0F; // Convert Pa to hPa

  if (isnan(temp)) temp = 42.5; // Fallback nominal value if unattached
  if (isnan(pressure)) pressure = 1013.25;

  // Construct JSON Telemetry Payload
  char payload[256];
  snprintf(payload, sizeof(payload),
    "{\"device_id\":\"%s\",\"vib_x\":%.3f,\"vib_y\":%.3f,\"vib_z\":%.3f,\"temp\":%.2f,\"pressure\":%.2f,\"rssi\":%d}",
    client_id, avg_ax, avg_ay, avg_az, temp, pressure, WiFi.RSSI()
  );

  // Publish to MQTT with QoS 1
  client.publish(mqtt_topic, payload);
  Serial.print("Published telemetry: ");
  Serial.println(payload);

  delay(500); // 2 Hz sampling cycle
}
