// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright 2025 Solder Party (original Basic keymap).
// Key names follow the original Solder Party KeebDeck Basic keymap.
#include <Arduino.h>
#include <Wire.h>

static constexpr uint8_t kAddress = 0x1f;
static constexpr int kSda = 21;
static constexpr int kScl = 22;
static const char *const kNames[6][12] = {
    {"ESC","F1","frei","F2","F3","F4","F5","F6","BACKSPACE","-","[","ENTER"},
    {"`","1","2","3","4","5","6","7","8","9","0","="},
    {"E","Q","W","TAB","R","T","Y","U","I","O","P","]"},
    {"FN","A","S","D","F","G","H","J","K","L",";","'"},
    {"LSHIFT","Z","X","C","V","B","N","M",",",".","/","UP"},
    {"LCTRL","LGUI","LALT","\\","SPACE1","SPACE2","SPACE3","RALT","LEFT","DOWN","RIGHT","RSHIFT"}
};
static bool seen[6][12];
static bool held[6][12];
static bool connected;
static unsigned uniquePositions;
static uint32_t events;
static uint32_t lastPoll;
static uint32_t lastConnect;

static bool readRegister(uint8_t reg, uint8_t &value) {
    Wire.beginTransmission(kAddress);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom(kAddress, size_t(1), true) != 1) return false;
    value = static_cast<uint8_t>(Wire.read());
    return true;
}

static void report() {
    unsigned down = 0;
    for (unsigned r = 0; r < 6; ++r)
        for (unsigned c = 0; c < 12; ++c) down += held[r][c];
    Serial.printf("STATUS I2C=%s Ereignisse=%lu Positionen=%u Gehalten=%u\n",
                  connected ? "OK" : "FEHLER", static_cast<unsigned long>(events), uniquePositions, down);
}

void setup() {
    Serial.begin(115200);
    Wire.begin(kSda, kScl, 100000);
    Wire.setTimeOut(20);
    Serial.println("\nKeebDeck Basic I2C-Test: SDA=21 SCL=22, Adresse 0x1F, 115200 Baud");
    Serial.println("Jede Taste einzeln druecken/loslassen. ? = Status, r = Zaehler zuruecksetzen.");
}

void loop() {
    while (Serial.available()) {
        const char command = static_cast<char>(Serial.read());
        if (command == '?') report();
        if (command == 'r') {
            memset(seen, 0, sizeof(seen));
            uniquePositions = 0;
            events = 0;
            report();
        }
    }
    const uint32_t now = millis();
    if (!connected) {
        if (now - lastConnect < 1000) return;
        lastConnect = now;
        uint8_t id = 0;
        connected = readRegister(0x00, id) && id == 0x6b;
        Serial.println(connected ? "I2C OK: KeebDeck ID=0x6B" : "Kein KeebDeck: Versorgung, SDA21, SCL22, GND pruefen.");
        return;
    }
    if (now - lastPoll < 5) return;
    lastPoll = now;
    uint8_t count = 0;
    if (!readRegister(0x01, count) || count > 31) {
        connected = false;
        Serial.println("I2C-Lesefehler; Suche wird wiederholt.");
        return;
    }
    // Drain first, then print. Zero is a valid ESC-release, never a sentinel.
    uint8_t batch[31];
    unsigned received = 0;
    for (; received < count; ++received) {
        if (!readRegister(0x02, batch[received])) {
            connected = false;
            break;
        }
    }
    for (unsigned i = 0; i < received; ++i) {
        const uint8_t event = batch[i];
        const unsigned row = (event >> 4) & 7;
        const unsigned col = event & 15;
        const bool pressed = (event & 0x80) != 0;
        if (row >= 6 || col >= 12) {
            Serial.printf("Ungueltiges Ereignis 0x%02X\n", event);
            continue;
        }
        if (pressed && !seen[row][col]) {
            seen[row][col] = true;
            ++uniquePositions;
        }
        held[row][col] = pressed;
        ++events;
        Serial.printf("%s %-10s R%u C%u [0x%02X]\n", pressed ? "DOWN" : "UP  ", kNames[row][col], row, col, event);
    }
}
