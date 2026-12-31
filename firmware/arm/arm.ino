// Arduino Nano + PCA9685. Receives joint angles over USB and drives the nine servos.
// The protocol is in docs/firmware.md.

#include <EEPROM.h>
#include <Wire.h>

const byte JOINTS = 7, SERVOS = 9;
const byte PCA = 0x40;
const float MAX_STEP = 6;  // degrees per 20 ms tick

struct Servo {
  byte channel, joint;
  int start[2];  // pulses at the joint's two reference angles, before calibration
};
const Servo servos[SERVOS] = {
  { 15, 0, { 1500, 2000 } },  // base
  { 14, 1, { 1500, 2000 } },  // shoulder, left
  { 13, 1, { 1500, 1000 } },  // shoulder, right
  { 12, 2, { 1000, 1500 } },  // elbow, left
  { 11, 2, { 2000, 1500 } },  // elbow, right
  { 10, 3, { 1500, 2000 } },  // forearm
  {  2, 4, { 1278, 1778 } },  // wrist
  {  1, 5, { 1500, 2000 } },  // tool
  {  0, 6, { 1278, 1778 } },  // gripper
};
//                          base shoulder elbow forearm wrist tool gripper
const int lowest[JOINTS]  = { -90,   0,  -100, -90,  -90, -90,  0 };
const int highest[JOINTS] = {  90, 180,     0,  90,   70,  90, 60 };
const int reference[JOINTS][2] = { { 0, 45 }, { 90, 45 }, { -90, -45 }, { 0, 45 }, { 0, -45 }, { 0, 45 }, { 0, 45 } };

struct Memory {
  int version;
  int pulse[SERVOS][2];
  int pose[JOINTS];  // where the arm was when it was switched off
} memory;
const int VERSION = 7311;

float now[JOINTS];
float target[JOINTS];
bool on = false;
unsigned long touched = 0;  // when `u` last moved a servo. 0: they're all off

// Noise from the servos can stop the bus. Nine ticks of the clock free it.
void busBegin() {
  Wire.end();
  for (byte i = 0; i < 9; i++) {
    pinMode(SCL, OUTPUT);
    digitalWrite(SCL, LOW);
    delayMicroseconds(5);
    pinMode(SCL, INPUT_PULLUP);
    delayMicroseconds(5);
  }
  Wire.begin();
  Wire.setClock(100000);
  Wire.setWireTimeout(3000, true);
}

bool pcaWrite(byte address, const byte *values, byte count) {
  for (byte attempt = 0; attempt < 3; attempt++) {
    Wire.beginTransmission(PCA);
    Wire.write(address);
    Wire.write(values, count);
    if (Wire.endTransmission() == 0) return true;
    busBegin();
  }
  return false;
}

bool pcaBegin() {
  const byte sleep = 0x10, rate = 121, wake = 0x20;  // 50 Hz, auto-increment
  busBegin();
  if (!pcaWrite(0x00, &sleep, 1) || !pcaWrite(0xFE, &rate, 1) || !pcaWrite(0x00, &wake, 1)) return false;
  delay(1);
  return true;
}

// 0 microseconds switches the servo off.
bool pulse(byte channel, int us) {
  const int ticks = us ? constrain(us, 500, 2500) * 4096L / 20000 : 4096;
  const byte values[] = { 0, 0, (byte)(ticks & 0xFF), (byte)(ticks >> 8) };
  return pcaWrite(0x06 + 4 * channel, values, 4);
}

void drive(byte i) {
  const byte j = servos[i].joint;
  const int *ref = reference[j], *us = memory.pulse[i];
  pulse(servos[i].channel, us[0] + (now[j] - ref[0]) * (us[1] - us[0]) / (ref[1] - ref[0]));
}

void defaults() {
  memory.version = VERSION;
  for (byte i = 0; i < SERVOS; i++)
    for (byte k = 0; k < 2; k++) memory.pulse[i][k] = servos[i].start[k];
  const int home[JOINTS] = { 0, 98, -88, 0, -35, 0, 20 };
  for (byte j = 0; j < JOINTS; j++) memory.pose[j] = home[j];
}

void switchOn() {
  if (on) return;
  for (byte i = 0; i < SERVOS; i++) {
    drive(i);
    if (i + 1 == SERVOS || servos[i + 1].joint != servos[i].joint) delay(80);  // one joint at a time, so the supply doesn't dip
  }
  on = true;
  touched = 0;
}

void switchOff() {
  for (byte i = 0; i < SERVOS; i++) pulse(servos[i].channel, 0);
  if (on) {
    for (byte j = 0; j < JOINTS; j++) memory.pose[j] = round(now[j]);
    EEPROM.put(0, memory);
  }
  on = false;
  touched = 0;
}

void report(bool pca) {
  Serial.print(F("arm "));
  Serial.print(pca ? F("ready") : F("no-pca"));
  for (byte j = 0; j < JOINTS; j++) { Serial.print(' '); Serial.print((int)round(now[j] * 10)); }
  for (byte i = 0; i < SERVOS; i++)
    for (byte k = 0; k < 2; k++) { Serial.print(' '); Serial.print(memory.pulse[i][k]); }
  Serial.println();
}

void obey(char *line) {
  int n[JOINTS] = {};
  byte count = 0;
  for (char *p = strchr(line, ' '); p && count < JOINTS; count++) {
    n[count] = strtol(p, &p, 10);
    if (*p != ' ') { count++; break; }
  }
  switch (line[0]) {
    case 'q':
      if (count == JOINTS)
        for (byte j = 0; j < JOINTS; j++) target[j] = constrain(n[j] / 10.0, lowest[j], highest[j]);
      return;
    case '1': switchOn(); break;
    case '0': switchOff(); break;
    case 'u':  // u servo microseconds
      if (count == 2 && n[0] >= 0 && n[0] < SERVOS && !pulse(servos[n[0]].channel, n[1])) {
        Serial.println(F("no-pca"));
        return;
      }
      if (!on) touched = millis() | 1;
      break;
    case 'c':  // c servo pulse-at-first-reference pulse-at-second-reference
      if (count == 3 && n[0] >= 0 && n[0] < SERVOS) { memory.pulse[n[0]][0] = n[1]; memory.pulse[n[0]][1] = n[2]; }
      break;
    case 's': EEPROM.put(0, memory); break;
    case 'd': defaults(); break;
    case '?': report(true); return;
    default: Serial.println(F("?")); return;
  }
  Serial.println(F("ok"));
}

void setup() {
  Serial.begin(115200);
  EEPROM.get(0, memory);
  if (memory.version != VERSION) defaults();
  for (byte j = 0; j < JOINTS; j++) now[j] = target[j] = memory.pose[j];
  const bool pca = pcaBegin();
  if (pca) switchOff();
  report(pca);
}

void loop() {
  static char line[64];
  static byte length = 0;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n') {
      line[length] = 0;
      if (length) obey(line);
      length = 0;
    } else if (c != '\r' && length < sizeof(line) - 1) {
      line[length++] = c;
    }
  }
  static unsigned long tick = 0;
  if (millis() - tick < 20) return;
  tick += 20;
  if (touched && (long)(millis() - touched) > 5000) switchOff();  // a servo that's stuck burns
  if (!on) return;
  for (byte j = 0; j < JOINTS; j++) now[j] += constrain(target[j] - now[j], -MAX_STEP, MAX_STEP);
  for (byte i = 0; i < SERVOS; i++) drive(i);
}
