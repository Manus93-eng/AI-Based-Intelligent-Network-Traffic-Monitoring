#include <WiFi.h>
#include <WiFiUdp.h>
#include <DHT.h>

#define DHTPIN 4
#define DHTTYPE DHT11

const char* ssid = "Jathushekan_4G";
const char* password = "ka0766974441";

const char* laptopIP = "192.168.8.102";
const int laptopPort = 5005;

WiFiUDP udp;
DHT dht(DHTPIN, DHTTYPE);

unsigned long sequence = 0;

void setup() {

  Serial.begin(115200);
  delay(2000);

  dht.begin();

  Serial.println("Node 1 Starting...");

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.println("Connecting to WiFi...");
  }

  Serial.println("WiFi Connected!");

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  Serial.println("Node 1 Ready");
}

void loop() {

  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  sequence++;

  String message = "{\"device\":\"ESP32_01\"";
  message += ",\"seq\":" + String(sequence);

  if (isnan(temperature) || isnan(humidity)) {

    Serial.println("Sensor reading failed!");

    message += ",\"temperature\":null";
    message += ",\"humidity\":null";

  } else {

    message += ",\"temperature\":" + String(temperature);
    message += ",\"humidity\":" + String(humidity);
  }

  message += ",\"mode\":\"NORMAL\"}";

  udp.beginPacket(laptopIP, laptopPort);
  udp.print(message);
  udp.endPacket();

  Serial.println(message);

  delay(2000);
}