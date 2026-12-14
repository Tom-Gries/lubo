#include "host_qmk.h"
#include "i2c_slave_kbd.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

host_i2c_registers_t host_i2c;
host_syscfg_registers_t host_syscfg;
static int lock_depth, irq_depth, gpio_calls, nvic_calls, post_init_calls;
static uint16_t last_keycode;
static bool user_accept = true;
#define CHECK(condition, message) do { if (!(condition)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, (message)); exit(1); } } while (0)
void Vector9C(void);
void board_init(void);
void keyboard_post_init_kb(void);
bool process_record_kb(uint16_t keycode, keyrecord_t *record);
void chSysLock(void) { CHECK(!irq_depth && lock_depth == 0, "thread lock context"); lock_depth++; }
void chSysUnlock(void) { CHECK(lock_depth == 1, "balanced thread lock"); lock_depth--; }
void host_irq_enter(void) { CHECK(!irq_depth && !lock_depth, "IRQ context"); irq_depth++; }
void host_irq_leave(void) { CHECK(irq_depth == 1, "balanced IRQ context"); irq_depth--; }
void rccEnableAPB1(uint32_t mask, bool low_power) {
    CHECK(mask == RCC_APB1ENR_I2C1EN && low_power, "enable only I2C1 clock");
}
void rccResetAPB1(uint32_t mask) {
    CHECK(mask == RCC_APB1RSTR_I2C1RST, "reset only I2C1");
    memset(&host_i2c, 0, sizeof(host_i2c));
}
void palSetLineMode(uint32_t line, uint32_t mode) {
    CHECK(line == B6 || line == B7, "I2C module must never touch matrix PA13 or other pins");
    CHECK(mode == (PAL_MODE_ALTERNATE(1) | PAL_STM32_OTYPE_OPENDRAIN), "I2C pins AF1 open drain");
    gpio_calls++;
}
void palClearLine(uint32_t line) { (void)line; CHECK(false, "no interrupt GPIO on Basic"); }
void nvicEnableVector(int vector, int priority) {
    CHECK(vector == I2C1_IRQn && priority == 3, "I2C1 vector and OSAL IRQ priority"); nvic_calls++;
}
void keyboard_post_init_user(void) { post_init_calls++; }
bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    CHECK(record != NULL, "forward key record"); last_keycode = keycode; return user_accept;
}
static void irq(uint32_t flags) {
    host_i2c.ISR = flags; Vector9C(); CHECK(!irq_depth && !lock_depth, "ISR balanced");
}
static void pointer_write(uint8_t reg, bool stop) {
    irq(I2C_ISR_ADDR);
    CHECK(host_i2c.ICR == I2C_ICR_ADDRCF, "address acknowledged");
    host_i2c.RXDR = reg; irq(I2C_ISR_RXNE);
    if (stop) { irq(I2C_ISR_STOPF); CHECK(host_i2c.ICR == I2C_ICR_STOPCF, "STOP cleared"); }
}
static void read_current(uint8_t *bytes, size_t count) {
    irq(I2C_ISR_ADDR | I2C_ISR_DIR);
    CHECK(host_i2c.ISR == I2C_ISR_TXE, "read address flushes stale TX data");
    for (size_t i = 0; i < count; i++) { irq(I2C_ISR_TXIS); bytes[i] = (uint8_t)host_i2c.TXDR; }
    irq(I2C_ISR_NACKF); CHECK(host_i2c.ICR == I2C_ICR_NACKCF, "final NACK cleared");
    irq(I2C_ISR_STOPF); CHECK(host_i2c.ICR == I2C_ICR_STOPCF, "read STOP cleared");
}
static void read_register(uint8_t reg, uint8_t *bytes, size_t count) {
    pointer_write(reg, false); read_current(bytes, count); // repeated START
}
static uint8_t count_events(void) { uint8_t count; read_register(1, &count, 1); return count; }
static uint8_t encoded(int row, int col, bool pressed) {
    return (uint8_t)((pressed ? 128 : 0) + row * 16 + col);
}
int main(void) {
    host_syscfg.CFGR1 = 0x80000001;
    board_init();
    CHECK(host_syscfg.CFGR1 == (0x80000001 | SYSCFG_CFGR1_PA11_PA12_RMP), "USB remap preserves unrelated bits");
    keyboard_post_init_kb();
    CHECK(post_init_calls == 1 && gpio_calls == 2 && nvic_calls == 1, "board init forwards user hook");
    CHECK(host_i2c.OAR1 == (I2C_OAR1_OA1EN | (0x1F << 1)), "7-bit slave address");
    CHECK(host_i2c.CR1 == (I2C_CR1_PE | I2C_CR1_RXIE | I2C_CR1_TXIE | I2C_CR1_ADDRIE |
                          I2C_CR1_STOPIE | I2C_CR1_NACKIE), "enabled I2C FIFO interrupt sources");
    uint8_t bytes[64] = {0};
    read_current(bytes, 2);
    CHECK(bytes[0] == 0x6B && bytes[1] == 0x6B, "default ID pointer does not increment");
    CHECK(count_events() == 0, "initial FIFO empty");

    keyrecord_t record = {0};
    record.event.key.row = 0; record.event.key.col = 0; record.event.pressed = false;
    user_accept = false;
    CHECK(!process_record_kb(0x29, &record) && last_keycode == 0x29, "forward original user result");
    CHECK(count_events() == 1, "zero Esc release is queued even when user hook returns false");
    read_register(2, bytes, 1);
    CHECK(bytes[0] == 0 && count_events() == 0, "zero byte is a valid counted Esc release");
    user_accept = true;

    // Exercise every original Basic matrix location and repeated ring wraparound.
    for (int pass = 0; pass < 3; pass++) for (int row = 0; row < 6; row++) for (int col = 0; col < 12; col++) {
        kbd_i2c_push_event((uint8_t)row, (uint8_t)col, true);
        kbd_i2c_push_event((uint8_t)row, (uint8_t)col, false);
        CHECK(count_events() == 2, "press and release queued");
        read_register(2, bytes, 2);
        CHECK(bytes[0] == encoded(row,col,true) && bytes[1] == encoded(row,col,false), "6x12 event order and coordinates");
        CHECK(count_events() == 0, "all counted events consumed");
    }
    for (int i = 0; i < 31; i++) kbd_i2c_push_event((uint8_t)(i/12), (uint8_t)(i%12), (i&1) != 0);
    CHECK(count_events() == 31, "FIFO usable capacity is 31");
    kbd_i2c_push_event(5, 11, true);
    CHECK(count_events() == 31, "overflow drops newest event");
    read_register(1, bytes, 2);
    CHECK(bytes[0] == 31 && bytes[1] == 31, "COUNT reads do not pop or auto-increment");
    read_register(2, bytes, 31);
    for (int i = 0; i < 31; i++) CHECK(bytes[i] == encoded(i/12,i%12,(i&1)!=0), "overflow preserves earlier FIFO order");
    CHECK(count_events() == 0, "overflow drain count");
    read_register(2, bytes, 1); CHECK(bytes[0] == 0, "empty POP returns zero");
    pointer_write(0, true); read_current(bytes, 1);
    CHECK(bytes[0] == 0x6B, "register pointer persists across STOP");
    read_register(0xFF, bytes, 1); CHECK(bytes[0] == 0xFF, "unknown register value");
    kbd_i2c_push_event(5, 11, true);
    kbd_i2c_slave_init();
    read_current(bytes, 1);
    CHECK(bytes[0] == 0x6B && count_events() == 0, "reinitialization resets pointer and FIFO");
    CHECK(gpio_calls == 4 && nvic_calls == 2, "no extra PA13 GPIO operations");
    puts("PASS: actual I2C FIFO/ISR and board hooks, 6x12 positions, zero Esc release, overflow, wraparound, no PA13 output");
    return 0;
}
