// Manual winding counter. One lever closure per revolution, in either direction.
#include <Arduino.h>
constexpr int lever=9; // D10, normally open contact to GND
bool stable, last;
unsigned long changed;
unsigned turns;
void setup() {
  Serial.begin(115200); pinMode(lever,INPUT_PULLUP);
  last=stable=digitalRead(lever); changed=millis();
}
void loop() {
  bool now=digitalRead(lever);
  if (now!=last) { last=now; changed=millis(); }
  if (now!=stable && millis()-changed>=20) {
    stable=now;
    if (!stable) Serial.printf("%u\n",++turns);
  }
  if (Serial.available()) {
    char c=Serial.read();
    if (c=='z') turns=0;
    if (c=='-' && turns) --turns;
    Serial.printf("turns=%u\n",turns);
  }
}
