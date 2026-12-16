#include <WiFi.h>
#include <WiFiUdp.h>

const char* ssid = "Jathushekan_4G";
const char* password = "ka0766974441";

const char* laptopIP = "192.168.8.102";
const int laptopPort = 5005;

WiFiUDP udp;

unsigned long sequence = 0;

void setup() {

  Serial.begin(115200);

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.println("Connecting to WiFi...");
  }

  Serial.println("WiFi Connected");
  Serial.println(WiFi.localIP());
}

void loop() {

  sequence++;

  String message = "{\"device\":\"ESP32_02\"";

  message += ",\"seq\":" + String(sequence);
  message += ",\"status\":\"ACTIVE\"";
  message += ",\"uptime\":" + String(millis() / 1000);
  message += ",\"mode\":\"NORMAL\"}";

  udp.beginPacket(laptopIP, laptopPort);
  udp.print(message);
  udp.endPacket();

  Serial.println(message);

  delay(1000);
}