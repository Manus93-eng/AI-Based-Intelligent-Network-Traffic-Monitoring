#include <WiFi.h>
#include <WiFiUdp.h>

// WiFi configuration
const char* ssid = "Jathushekan_4G";
const char* password = "ka0766974441";

// Laptop configuration
const char* laptopIP = "192.168.8.102";
const int laptopPort = 5005;
const int alertPort = 5006;

// LED pins
#define GREEN_LED 18
#define YELLOW_LED 19
#define RED_LED 23

// Button pins
#define B1 25
#define B2 26
#define B3 27

WiFiUDP udp;

String mode = "NORMAL";

unsigned long sequence = 0;
unsigned long lastSend = 0;
unsigned long sendInterval = 2000;

unsigned long lastAlert = 0;
bool alertReceived = false;


// ----------------------------------------
// LED control
// ----------------------------------------

void setLED(String state) {

  digitalWrite(GREEN_LED, LOW);
  digitalWrite(YELLOW_LED, LOW);
  digitalWrite(RED_LED, LOW);

  if (state == "NORMAL") {
    digitalWrite(GREEN_LED, HIGH);
  }
  else if (state == "SUSPICIOUS") {
    digitalWrite(YELLOW_LED, HIGH);
  }
  else if (state == "ANOMALY") {
    digitalWrite(RED_LED, HIGH);
  }
}


// ----------------------------------------
// Button control
// ----------------------------------------

void readButtons() {

  static int previous = 0;
  static int stable = 0;
  static int pressed = 0;
  static unsigned long changedAt = 0;

  int buttons = 0;

  if (digitalRead(B1) == LOW) buttons |= 1;
  if (digitalRead(B2) == LOW) buttons |= 2;
  if (digitalRead(B3) == LOW) buttons |= 4;

  // Debouncing
  if (buttons != previous) {
    previous = buttons;
    changedAt = millis();
  }

  if (millis() - changedAt < 50) {
    return;
  }

  if (buttons == stable) {
    return;
  }

  stable = buttons;

  // Remember pressed buttons
  if (stable != 0) {
    pressed |= stable;
    return;
  }

  // B2 + B3: Large packet traffic
  if ((pressed & 6) == 6) {

    mode = "LARGE";
    sendInterval = 1000;
  }

  // B1: Normal traffic
  else if (pressed & 1) {

    mode = "NORMAL";
    sendInterval = 2000;
  }

  // B2: Burst traffic
  else if (pressed & 2) {

    mode = "BURST";
    sendInterval = 100;
  }

  // B3: Irregular traffic
  else if (pressed & 4) {

    mode = "IRREGULAR";
    sendInterval = random(100, 4001);
  }

  pressed = 0;

  Serial.print("Traffic mode changed to: ");
  Serial.println(mode);
}


// ----------------------------------------
// Generate and transmit UDP packets
// ----------------------------------------

void sendTraffic() {

  sequence++;

  String message = "{\"device\":\"ESP32_03\"";

  message += ",\"seq\":" + String(sequence);
  message += ",\"mode\":\"" + mode + "\"";
  message += ",\"value\":100";

  // Add extra payload for large packets
  if (mode == "LARGE") {

    message += ",\"payload\":\"";

    for (int i = 0; i < 1200; i++) {
      message += "X";
    }

    message += "\"";
  }

  message += "}";

  // Send data to laptop
  udp.beginPacket(laptopIP, laptopPort);
  udp.print(message);
  int result = udp.endPacket();

  Serial.print("Mode: ");
  Serial.print(mode);

  Serial.print(" | Sequence: ");
  Serial.print(sequence);

  Serial.print(" | Packet size: ");
  Serial.print(message.length());

  Serial.print(" bytes");

  if (result == 1) {
    Serial.println(" | UDP Sent");
  }
  else {
    Serial.println(" | UDP Failed");
  }
}


// ----------------------------------------
// Receive AI alert messages
// ----------------------------------------

void receiveAlert() {

  int packetSize = udp.parsePacket();

  if (packetSize > 0) {

    IPAddress expectedIP;
    expectedIP.fromString(laptopIP);

    // Accept messages from the laptop only
    if (udp.remoteIP() != expectedIP) {

      while (udp.available()) {
        udp.read();
      }

      return;
    }

    char buffer[100];

    int len = udp.read(buffer, sizeof(buffer) - 1);

    if (len > 0) {

      buffer[len] = '\0';

      String alert = String(buffer);
      alert.trim();

      if (alert == "NORMAL" ||
          alert == "SUSPICIOUS" ||
          alert == "ANOMALY") {

        Serial.print("AI Alert Received: ");
        Serial.println(alert);

        setLED(alert);

        lastAlert = millis();
        alertReceived = true;
      }
    }
  }
}


// ----------------------------------------
// Setup
// ----------------------------------------

void setup() {

  Serial.begin(115200);
  delay(2000);

  Serial.println("Node 3 Starting...");

  // Configure LEDs
  pinMode(GREEN_LED, OUTPUT);
  pinMode(YELLOW_LED, OUTPUT);
  pinMode(RED_LED, OUTPUT);

  // Configure push buttons
  pinMode(B1, INPUT_PULLUP);
  pinMode(B2, INPUT_PULLUP);
  pinMode(B3, INPUT_PULLUP);

  // Initially turn off all LEDs
  setLED("OFF");

  // Connect to WiFi
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {

    delay(500);
    Serial.println("Connecting to WiFi...");
  }

  Serial.println("WiFi Connected!");

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  // Listen for AI feedback
  udp.begin(alertPort);

  Serial.println("Node 3 Ready");
  Serial.println("Default mode: NORMAL");

  Serial.println("B1: Normal traffic");
  Serial.println("B2: Burst traffic");
  Serial.println("B3: Irregular traffic");
  Serial.println("B2 + B3: Large packet traffic");
}


// ----------------------------------------
// Main loop
// ----------------------------------------

void loop() {

  readButtons();

  receiveAlert();

  unsigned long currentTime = millis();

  // Generate network traffic
  if (currentTime - lastSend >= sendInterval) {

    lastSend = currentTime;

    sendTraffic();

    // Random interval for irregular traffic
    if (mode == "IRREGULAR") {

      sendInterval = random(100, 4001);
    }
  }

  // Turn off LEDs if AI feedback stops
  if (alertReceived &&
      millis() - lastAlert > 15000) {

    setLED("OFF");
    alertReceived = false;

    Serial.println("AI feedback timeout");
  }

  delay(1);
}