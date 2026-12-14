// Copyright 2026 eggfly (TypixDeck / TypixDeck)
// SPDX-License-Identifier: GPL-2.0-or-later
//
// KeebDeck Basic adaptation, 2026-12-11, of TypixDeck's existing STM32F042
// I2Cv2 slave implementation (e7832754567bc008b9e117d728794d9f9f75278a).
// PB6=SCL, PB7=SDA. The original Basic design has 4.7k pull-ups R5/R6 to
// 3.3V; confirm that the actual board has these resistors populated.
//
// QMK's GENERIC_STM32_F042X6 configuration keeps HSI enabled, selects HSI
// as the I2C1 kernel clock and disables the competing HAL I2C1 driver.
//
// Slave address: 0x1F (7-bit). This is the existing TypixDeck protocol,
// NOT the BBQ10 register protocol, despite using the same address.
// Write one register-pointer byte, then read one or more bytes:
//   0x00 ID          fixed protocol identifier 0x6B (retained from upstream)
//   0x01 FIFO_COUNT  number of queued key events (0..31)
//   0x02 FIFO_POP    each byte removes one event; empty reads return 0x00
// The register pointer does not auto-increment and persists across STOP.
//
// Event byte: bit7=pressed, bits6:4=row (0..5), bits3:0=column (0..11).
// On the original 6x12 Basic, release of Esc at (0,0) IS a valid 0x00.
// The host must read FIFO_COUNT and consume exactly that many events;
// it must not discard zero-valued events or use zero as an end marker.
//
// No interrupt output: PA13 is Basic matrix COL0, not an available INT
// pin. Poll FIFO_COUNT. FIFO/ISR logic is retained from upstream.
//
// TIMINGR is retained for the upstream 8MHz I2C1 kernel configuration.
// Actual 100/400kHz bus operation still requires hardware validation.

#include "quantum.h"
#include <hal.h>
#include "i2c_slave_kbd.h"

#define KBD_I2C_ADDR 0x1F
#define KBD_ID_BYTE  0x6B

#define REG_ID         0x00
#define REG_FIFO_COUNT 0x01
#define REG_FIFO_POP   0x02

#define FIFO_LEN 32   // power of two not required; indices always < FIFO_LEN

static volatile uint8_t s_fifo[FIFO_LEN];
static volatile uint8_t s_head;    // producer (key events)
static volatile uint8_t s_tail;    // consumer (I2C ISR)
static volatile uint8_t s_regptr;

static inline uint8_t fifo_count(void) {
    return (uint8_t)((s_head + FIFO_LEN - s_tail) % FIFO_LEN);
}

// Keep the upstream notification hook; no GPIO is touched on Basic.
static void int_line_update(void) {
    // KeebDeck Basic adaptation, 2026-12-11: PA13 is matrix COL0.
    // No spare INT pin is required; the ESP polls REG_FIFO_COUNT.
}

void kbd_i2c_push_event(uint8_t row, uint8_t col, bool pressed) {
    uint8_t b = (uint8_t)((pressed ? 0x80 : 0x00) | ((row & 0x07) << 4) | (col & 0x0F));
    chSysLock();
    uint8_t next = (uint8_t)((s_head + 1) % FIFO_LEN);
    if (next != s_tail) {   // on overflow the newest event is dropped
        s_fifo[s_head] = b;
        s_head = next;
    }
    int_line_update();
    chSysUnlock();
}

static uint8_t fifo_pop_isr(void) {
    if (s_head == s_tail) {
        return 0x00;
    }
    uint8_t b = s_fifo[s_tail];
    s_tail = (uint8_t)((s_tail + 1) % FIFO_LEN);
    int_line_update();
    return b;
}

// I2C1 global interrupt (IRQ 23 -> vector offset 0x9C on STM32F0)
OSAL_IRQ_HANDLER(Vector9C) {
    OSAL_IRQ_PROLOGUE();

    uint32_t isr = I2C1->ISR;

    if (isr & I2C_ISR_ADDR) {
        if (isr & I2C_ISR_DIR) {
            // Slave-transmitter phase starting: flush stale TXDR
            I2C1->ISR = I2C_ISR_TXE;
        }
        I2C1->ICR = I2C_ICR_ADDRCF;
    }
    if (isr & I2C_ISR_RXNE) {
        // Master write: (re)position the register pointer. Extra written
        // bytes just keep overwriting it; no writable registers yet.
        s_regptr = (uint8_t)I2C1->RXDR;
    }
    if (isr & I2C_ISR_TXIS) {
        uint8_t v;
        switch (s_regptr) {
            case REG_ID:         v = KBD_ID_BYTE;    break;
            case REG_FIFO_COUNT: v = fifo_count();   break;
            case REG_FIFO_POP:   v = fifo_pop_isr(); break;
            default:             v = 0xFF;           break;
        }
        I2C1->TXDR = v;
    }
    if (isr & I2C_ISR_NACKF) {
        I2C1->ICR = I2C_ICR_NACKCF;
    }
    if (isr & I2C_ISR_STOPF) {
        I2C1->ICR = I2C_ICR_STOPCF;
    }

    OSAL_IRQ_EPILOGUE();
}

void kbd_i2c_slave_init(void) {
    s_head = s_tail = 0;
    s_regptr = REG_ID;

    rccEnableAPB1(RCC_APB1ENR_I2C1EN, true);
    rccResetAPB1(RCC_APB1RSTR_I2C1RST);

    // PB6=I2C1_SCL, PB7=I2C1_SDA, AF1 open-drain (external pull-ups)
    palSetLineMode(B6, PAL_MODE_ALTERNATE(1) | PAL_STM32_OTYPE_OPENDRAIN);
    palSetLineMode(B7, PAL_MODE_ALTERNATE(1) | PAL_STM32_OTYPE_OPENDRAIN);

    I2C1->CR1 = 0;                       // PE=0 while configuring
    I2C1->TIMINGR = 0x00310309;          // RM0091: 8 MHz kernel, 400 kHz
    I2C1->OAR1 = 0;
    I2C1->OAR1 = I2C_OAR1_OA1EN | (KBD_I2C_ADDR << 1);
    I2C1->CR1 = I2C_CR1_PE | I2C_CR1_ADDRIE | I2C_CR1_RXIE | I2C_CR1_TXIE |
                I2C_CR1_STOPIE | I2C_CR1_NACKIE;

    nvicEnableVector(I2C1_IRQn, 3);

    // KeebDeck Basic: leave PA13 under the QMK matrix driver.
}
