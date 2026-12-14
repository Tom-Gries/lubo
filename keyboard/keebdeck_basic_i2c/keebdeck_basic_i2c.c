// Copyright 2025 Solder Party
// Copyright 2026 eggfly (TypixDeck / TypixDeck)
// SPDX-License-Identifier: GPL-2.0-or-later
//
// KeebDeck Basic I2C integration, 2026-12-11. Original 6x12 matrix,
// keymap and USB remap retained; I2C event hooks reused from TypixDeck.

#include "hal.h"
#include "quantum.h"
#include "i2c_slave_kbd.h"

void board_init(void) {
    // Remap PA11->PA9 and PA12->PA10 for USB (original Basic wiring).
    SYSCFG->CFGR1 |= SYSCFG_CFGR1_PA11_PA12_RMP;
}

void keyboard_post_init_kb(void) {
    kbd_i2c_slave_init();
    keyboard_post_init_user();
}

bool process_record_kb(uint16_t keycode, keyrecord_t *record) {
    kbd_i2c_push_event(record->event.key.row, record->event.key.col, record->event.pressed);
    return process_record_user(keycode, record);
}
