#pragma once
/* Native hardware boundary only; production DAP/GPIO C files remain unchanged. */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#ifdef _MSC_VER
#define __GNUC__ 1
#define __attribute__(...)
#define __STATIC_INLINE static __inline
#define __STATIC_FORCEINLINE static __inline
#define __WEAK
#endif
#define CONFIG_DEBUG_PROBE_IFACE_SWD 1
#define CONFIG_DEBUG_PROBE_IFACE_JTAG 0
#define CONFIG_DEBUG_PROBE_GPIO_TCK 10
#define CONFIG_DEBUG_PROBE_GPIO_TMS 8
#define CONFIG_DEBUG_PROBE_GPIO_TDI 7
#define CONFIG_DEBUG_PROBE_GPIO_TDO 9
#define CONFIG_DEBUG_PROBE_GPIO_NRESET 11
#define CONFIG_SERIAL_HANDLER_GPIO_BOOT 4
#define CONFIG_SERIAL_HANDLER_GPIO_RST 7
#define CONFIG_SERIAL_HANDLER_GPIO_RXD 6
#define CONFIG_SERIAL_HANDLER_GPIO_TXD 5
#define CONFIG_BRIDGE_GPIO_LED1 12
#define CONFIG_BRIDGE_GPIO_LED2 13
#define CONFIG_BRIDGE_GPIO_LED3 14
#define CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ 240
#define BIT64(n) (UINT64_C(1) << (n))
#define GPIO_PORT_0 0
#define GPIO_FUNC0_OUT_SEL_CFG_REG 0x1000U
#define REG_READ(address) ((uint32_t)(address))
#define REG_WRITE(address, value) ((void)(address), (void)(value))
typedef int esp_err_t;
typedef int gpio_num_t;
typedef int gpio_mode_t;
typedef unsigned TickType_t;
enum { ESP_OK = 0, ESP_FAIL = -1, ESP_ERR_INVALID_STATE = 0x103 };
enum { GPIO_MODE_DISABLE = 0, GPIO_MODE_INPUT = 1, GPIO_MODE_OUTPUT = 2,
       GPIO_MODE_OUTPUT_OD = 6, GPIO_MODE_INPUT_OUTPUT_OD = 7 };
enum { GPIO_PULLUP_DISABLE = 0, GPIO_PULLUP_ENABLE = 1,
       GPIO_PULLDOWN_DISABLE = 0, GPIO_PULLDOWN_ENABLE = 1,
       GPIO_INTR_DISABLE = 0, GPIO_PULLUP_ONLY = 1 };
typedef struct {
    uint64_t pin_bit_mask;
    gpio_mode_t mode;
    int pull_up_en, pull_down_en, intr_type;
} gpio_config_t;
typedef struct { int unused; } gpio_dev_t;
extern gpio_dev_t host_gpio_device;
#define GPIO_LL_GET_HW(port) (&host_gpio_device)
typedef struct host_bundle *dedic_gpio_bundle_handle_t;
typedef struct {
    const int *gpio_array;
    size_t array_size;
    struct { unsigned in_en : 1; unsigned out_en : 1; } flags;
} dedic_gpio_bundle_config_t;
void host_error_check(esp_err_t result, const char *expression, int line);
#define ESP_ERROR_CHECK(expression) host_error_check((expression), #expression, __LINE__)
#define ESP_LOGI(...) ((void)0)
esp_err_t gpio_config(const gpio_config_t *config);
esp_err_t gpio_set_level(gpio_num_t pin, uint32_t level);
int gpio_get_level(gpio_num_t pin);
esp_err_t gpio_reset_pin(gpio_num_t pin);
esp_err_t gpio_set_pull_mode(gpio_num_t pin, int pull);
void gpio_ll_output_enable(gpio_dev_t *device, int pin);
void gpio_ll_output_disable(gpio_dev_t *device, int pin);
void gpio_ll_input_enable(gpio_dev_t *device, int pin);
void gpio_ll_input_disable(gpio_dev_t *device, int pin);
void gpio_ll_set_level(gpio_dev_t *device, int pin, uint32_t level);
esp_err_t dedic_gpio_new_bundle(const dedic_gpio_bundle_config_t *config,
                                dedic_gpio_bundle_handle_t *handle);
esp_err_t dedic_gpio_del_bundle(dedic_gpio_bundle_handle_t handle);
esp_err_t dedic_gpio_get_out_mask(dedic_gpio_bundle_handle_t handle, uint32_t *mask);
esp_err_t dedic_gpio_get_in_mask(dedic_gpio_bundle_handle_t handle, uint32_t *mask);
void dedic_gpio_cpu_ll_write_mask(uint32_t mask, uint32_t value);
uint32_t dedic_gpio_cpu_ll_read_in(void);
int64_t esp_timer_get_time(void);
void esp_rom_delay_us(uint32_t delay);
