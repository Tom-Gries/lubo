#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Hardware and QMK boundary only; the production I2C module is compiled intact.
typedef struct {
    volatile uint32_t CR1, CR2, OAR1, OAR2, TIMINGR, TIMEOUTR, ISR, ICR, PECR, RXDR, TXDR;
} host_i2c_registers_t;
typedef struct { volatile uint32_t CFGR1; } host_syscfg_registers_t;
extern host_i2c_registers_t host_i2c;
extern host_syscfg_registers_t host_syscfg;
#define I2C1 (&host_i2c)
#define SYSCFG (&host_syscfg)
#define SYSCFG_CFGR1_PA11_PA12_RMP (1U << 4)
#define RCC_APB1ENR_I2C1EN (1U << 21)
#define RCC_APB1RSTR_I2C1RST (1U << 21)
#define I2C_OAR1_OA1EN (1U << 15)
#define I2C_CR1_PE (1U << 0)
#define I2C_CR1_TXIE (1U << 1)
#define I2C_CR1_RXIE (1U << 2)
#define I2C_CR1_ADDRIE (1U << 3)
#define I2C_CR1_NACKIE (1U << 4)
#define I2C_CR1_STOPIE (1U << 5)
#define I2C_ISR_TXE (1U << 0)
#define I2C_ISR_TXIS (1U << 1)
#define I2C_ISR_RXNE (1U << 2)
#define I2C_ISR_ADDR (1U << 3)
#define I2C_ISR_NACKF (1U << 4)
#define I2C_ISR_STOPF (1U << 5)
#define I2C_ISR_DIR (1U << 16)
#define I2C_ICR_ADDRCF (1U << 3)
#define I2C_ICR_NACKCF (1U << 4)
#define I2C_ICR_STOPCF (1U << 5)
#define I2C1_IRQn 23
#define A13 13U
#define B6 22U
#define B7 23U
#define PAL_MODE_ALTERNATE(n) (0x100U | (n))
#define PAL_STM32_OTYPE_OPENDRAIN 0x200U
#define PAL_MODE_OUTPUT_OPENDRAIN 0x300U
#define PAL_MODE_INPUT 0U
#define OSAL_IRQ_HANDLER(name) void name(void)
#define OSAL_IRQ_PROLOGUE() host_irq_enter()
#define OSAL_IRQ_EPILOGUE() host_irq_leave()
void host_irq_enter(void);
void host_irq_leave(void);
void chSysLock(void);
void chSysUnlock(void);
void rccEnableAPB1(uint32_t mask, bool low_power);
void rccResetAPB1(uint32_t mask);
void palSetLineMode(uint32_t line, uint32_t mode);
void palClearLine(uint32_t line);
void nvicEnableVector(int vector, int priority);

typedef struct { struct { struct { uint8_t row, col; } key; bool pressed; } event; } keyrecord_t;
void keyboard_post_init_user(void);
bool process_record_user(uint16_t keycode, keyrecord_t *record);
