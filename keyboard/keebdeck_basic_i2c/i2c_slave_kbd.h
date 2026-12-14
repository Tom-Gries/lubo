// Copyright 2026 eggfly (TypixDeck / TypixDeck)
// SPDX-License-Identifier: GPL-2.0-or-later
//
// I2C slave interface: streams every matrix key event to the ESP32-S3.
// See i2c_slave_kbd.c for the register map / event byte format.
#pragma once

#include <stdint.h>
#include <stdbool.h>

void kbd_i2c_slave_init(void);
void kbd_i2c_push_event(uint8_t row, uint8_t col, bool pressed);
