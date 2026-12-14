#include "host_esp.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "DAP_config.h"
#include "DAP.h"

/* Independent input/output channel allocators and a target nRESET pull-up.
 * The target may also hold this wire LOW independently of the ESP output. */
gpio_dev_t host_gpio_device;
typedef struct { int mode, latch; bool input; } pin_state_t;
static pin_state_t pins[49];
static bool external_reset_low, fail_allocation;
static uint32_t out_used, in_used;
static int bundle_count, reset_config_count, reset_write_count;
static struct { char kind; uint32_t value; } reset_events[32];
static size_t reset_event_count;
struct host_bundle { bool active; int pin; uint32_t out_mask, in_mask; };
static struct host_bundle bundles[8];
#define CHECK(condition, message) do { if (!(condition)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, (message)); exit(1); } } while (0)
static void reset_event(char kind, uint32_t value) {
    CHECK(reset_event_count < 32, "reset event overflow");
    reset_events[reset_event_count].kind = kind;
    reset_events[reset_event_count++].value = value;
}
static void check_pin(int pin) {
    CHECK(pin > 0 && pin < 49, "unexpected GPIO0 or invalid GPIO");
}
static void check_reset_mode(void) {
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_NRESET].mode == GPIO_MODE_INPUT_OUTPUT_OD,
          "nRESET must be input/output open drain");
}
void host_error_check(esp_err_t result, const char *expression, int line) {
    if (result != ESP_OK) {
        fprintf(stderr, "EXPECTED DRIVER GUARD: line %d: %s\n", line, expression);
        exit(77);
    }
}
esp_err_t gpio_set_level(gpio_num_t pin, uint32_t level) {
    check_pin(pin);
    pins[pin].latch = level ? 1 : 0;
    if (pin == CONFIG_DEBUG_PROBE_GPIO_NRESET) {
        CHECK(pins[pin].mode == GPIO_MODE_DISABLE || pins[pin].mode == GPIO_MODE_INPUT ||
              pins[pin].mode == GPIO_MODE_INPUT_OUTPUT_OD,
              "nRESET write while push-pull configured");
        reset_write_count++;
        reset_event('L', level ? 1U : 0U);
    }
    return ESP_OK;
}
esp_err_t gpio_config(const gpio_config_t *config) {
    for (int pin = 0; pin < 49; pin++) {
        if (!(config->pin_bit_mask & BIT64(pin))) continue;
        check_pin(pin);
        pins[pin].mode = config->mode;
        pins[pin].input = (config->mode & GPIO_MODE_INPUT) != 0;
        if (pin == CONFIG_DEBUG_PROBE_GPIO_NRESET) {
            check_reset_mode();
            CHECK(pins[pin].latch == 1, "reset enabled before release latch");
            CHECK(config->pull_down_en == GPIO_PULLDOWN_DISABLE, "nRESET pulldown");
            reset_config_count++;
            reset_event('C', (uint32_t)config->mode);
        }
    }
    return ESP_OK;
}
int gpio_get_level(gpio_num_t pin) {
    check_pin(pin);
    if (pin == CONFIG_DEBUG_PROBE_GPIO_NRESET) {
        check_reset_mode();
        return pins[pin].latch && !external_reset_low;
    }
    return pins[pin].latch;
}
esp_err_t gpio_reset_pin(gpio_num_t pin) {
    check_pin(pin); pins[pin].mode = GPIO_MODE_INPUT; pins[pin].input = true;
    return ESP_OK;
}
esp_err_t gpio_set_pull_mode(gpio_num_t pin, int pull) {
    check_pin(pin); (void)pull; return ESP_OK;
}
void gpio_ll_output_enable(gpio_dev_t *device, int pin) {
    (void)device; check_pin(pin); pins[pin].mode = GPIO_MODE_OUTPUT;
    CHECK(pin != CONFIG_DEBUG_PROBE_GPIO_NRESET, "nRESET push-pull enable");
}
void gpio_ll_output_disable(gpio_dev_t *device, int pin) {
    (void)device; check_pin(pin); pins[pin].mode = GPIO_MODE_INPUT;
}
void gpio_ll_input_enable(gpio_dev_t *device, int pin) {
    (void)device; check_pin(pin); pins[pin].input = true;
}
void gpio_ll_input_disable(gpio_dev_t *device, int pin) {
    (void)device; check_pin(pin); pins[pin].input = false;
}
void gpio_ll_set_level(gpio_dev_t *device, int pin, uint32_t level) {
    (void)device; (void)gpio_set_level(pin, level);
}
static uint32_t allocate_channel(uint32_t *used) {
    for (unsigned bit = 0; bit < 8; bit++) {
        uint32_t mask = 1U << bit;
        if (!(*used & mask)) { *used |= mask; return mask; }
    }
    CHECK(false, "dedicated GPIO capacity exhausted"); return 0;
}
esp_err_t dedic_gpio_new_bundle(const dedic_gpio_bundle_config_t *config,
                                dedic_gpio_bundle_handle_t *handle) {
    if (fail_allocation) return ESP_FAIL;
    CHECK(config->array_size == 1, "one real pin per bundle; no padding GPIO");
    CHECK(bundle_count < 8, "too many GPIO bundles");
    int pin = config->gpio_array[0];
    check_pin(pin);
    CHECK(pin == CONFIG_DEBUG_PROBE_GPIO_TCK || pin == CONFIG_DEBUG_PROBE_GPIO_TMS,
          "allocation touched unrelated pin");
    struct host_bundle *bundle = &bundles[bundle_count++];
    bundle->active = true; bundle->pin = pin;
    bundle->out_mask = config->flags.out_en ? allocate_channel(&out_used) : 0;
    bundle->in_mask = config->flags.in_en ? allocate_channel(&in_used) : 0;
    *handle = bundle; return ESP_OK;
}
esp_err_t dedic_gpio_del_bundle(dedic_gpio_bundle_handle_t handle) {
    CHECK(handle != NULL && handle->active, "delete invalid or unallocated bundle");
    out_used &= ~handle->out_mask; in_used &= ~handle->in_mask;
    handle->active = false; return ESP_OK;
}
esp_err_t dedic_gpio_get_out_mask(dedic_gpio_bundle_handle_t handle, uint32_t *mask) {
    CHECK(handle && handle->active, "get mask for invalid bundle");
    *mask = handle->out_mask; return ESP_OK;
}
esp_err_t dedic_gpio_get_in_mask(dedic_gpio_bundle_handle_t handle, uint32_t *mask) {
    CHECK(handle && handle->active, "get mask for invalid bundle");
    *mask = handle->in_mask; return ESP_OK;
}
void dedic_gpio_cpu_ll_write_mask(uint32_t mask, uint32_t value) {
    CHECK(!(mask & ~out_used), "write to unallocated dedicated output");
    for (int i = 0; i < bundle_count; i++)
        if (bundles[i].active && (bundles[i].out_mask & mask))
            (void)gpio_set_level(bundles[i].pin, (value & bundles[i].out_mask) != 0);
}
uint32_t dedic_gpio_cpu_ll_read_in(void) {
    uint32_t value = 0;
    for (int i = 0; i < bundle_count; i++)
        if (bundles[i].active && pins[bundles[i].pin].latch) value |= bundles[i].in_mask;
    return value;
}
int64_t esp_timer_get_time(void) { static int64_t time; return time++; }
void esp_rom_delay_us(uint32_t delay) { reset_event('D', delay); }

/* Link boundaries only. Any protocol operation fails: these tests do not
 * replace the actual SWD engine or generate/debug an SWD transaction. */
void SWJ_Sequence(uint32_t count, const uint8_t *data) {
    (void)count; (void)data; CHECK(false, "unexpected SWJ sequence");
}
void SWD_Sequence(uint32_t info, const uint8_t *out, uint8_t *in) {
    (void)info; (void)out; (void)in; CHECK(false, "unexpected SWD sequence");
}
uint8_t SWD_Transfer(uint32_t request, uint32_t *data) {
    (void)request; (void)data; CHECK(false, "unexpected SWD transfer"); return 0;
}

static void swj_reset(bool release, bool select, bool expected_high) {
    uint8_t request[7] = { ID_DAP_SWJ_Pins, release ? 0x80 : 0x00,
                          select ? 0x80 : 0x00, 0, 0, 0, 0 };
    uint8_t response[64] = {0};
    uint32_t length = DAP_ProcessCommand(request, response);
    CHECK((length & 0xFFFFU) == 2, "SWJ pins response length");
    CHECK(response[0] == ID_DAP_SWJ_Pins, "SWJ command echo");
    CHECK(((response[1] & 0x80) != 0) == expected_high, "physical nRESET readback");
}
static void command(uint8_t id, uint8_t argument, uint8_t expected) {
    uint8_t request[64] = { id, argument }, response[64] = {0};
    DAP_ProcessCommand(request, response);
    CHECK(response[0] == id && response[1] == expected, "DAP command result");
}
int main(int argc, char **argv) {
    DAP_Setup();
    check_reset_mode();
    CHECK(reset_config_count == 1 && reset_write_count == 1, "startup reset configuration");
    CHECK(reset_events[0].kind == 'L' && reset_events[0].value == 1 &&
          reset_events[1].kind == 'C', "release latch must precede output enable");
    CHECK(bundle_count == 0, "SWD channels allocated before connect");
    swj_reset(false, true, false);
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_NRESET].latch == 0, "assert reset before connect");
    if (argc > 1 && !strcmp(argv[1], "occupied-channel")) out_used = 1;
    if (argc > 1 && !strcmp(argv[1], "allocation-failure")) fail_allocation = true;
    command(ID_DAP_Connect, DAP_PORT_SWD, DAP_PORT_SWD);
    CHECK(argc == 1, "missing guard on failed or shifted allocation");
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_NRESET].latch == 0,
          "DAP_Connect must retain asserted reset");
    CHECK(reset_config_count == 1, "connect must not reinitialize reset");
    CHECK(bundle_count == 2 && out_used == 1 && in_used == 1,
          "SWCLK dedicated output and SWDIO dedicated input required");
    CHECK(bundles[0].pin == CONFIG_DEBUG_PROBE_GPIO_TCK && bundles[0].out_mask == 1 &&
          bundles[1].pin == CONFIG_DEBUG_PROBE_GPIO_TMS && bundles[1].out_mask == 0 &&
          bundles[1].in_mask == 1, "dedicated channel mapping");
    debug_probe_swdio_out_disable();
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_TMS].mode == GPIO_MODE_INPUT,
          "SWDIO must release its output for target turnaround");
    debug_probe_swdio_out_enable();
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_TMS].mode == GPIO_MODE_OUTPUT,
          "SWDIO must restore the ordinary GPIO output after turnaround");
    swj_reset(true, true, true);
    external_reset_low = true;
    swj_reset(true, false, false); /* Read wire, not output latch. */
    external_reset_low = false;
    swj_reset(false, false, true); /* Unselected reset must not change. */
    debug_probe_swclk_clr(); debug_probe_swdio_set();
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_TCK].latch == 0 &&
          pins[CONFIG_DEBUG_PROBE_GPIO_TMS].latch == 1 &&
          debug_probe_swdio_read() == 1, "SWDIO mask addresses SWDIO only");
    debug_probe_swclk_set(); debug_probe_swdio_clr();
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_TCK].latch == 1 &&
          pins[CONFIG_DEBUG_PROBE_GPIO_TMS].latch == 0 &&
          debug_probe_swdio_read() == 0, "independent SWCLK/SWDIO channels");
    reset_event_count = 0;
    uint8_t request[64] = { ID_DAP_ResetTarget }, response[64] = {0};
    DAP_ProcessCommand(request, response);
    CHECK(response[0] == ID_DAP_ResetTarget && response[1] == DAP_OK && response[2] == 1,
          "ResetTarget advertises implemented sequence");
    CHECK(reset_event_count == 4 &&
          reset_events[0].kind == 'L' && reset_events[0].value == 0 &&
          reset_events[1].kind == 'D' && reset_events[1].value >= 20000 &&
          reset_events[2].kind == 'L' && reset_events[2].value == 1 &&
          reset_events[3].kind == 'D' && reset_events[3].value >= 1000,
          "reset pulse must hold LOW then release with settling time");
    swj_reset(false, true, false);
    command(ID_DAP_Disconnect, 0, DAP_OK);
    CHECK(pins[CONFIG_DEBUG_PROBE_GPIO_NRESET].latch == 1, "disconnect releases reset");
    CHECK(out_used == 0 && in_used == 0, "disconnect releases GPIO bundles");
    command(ID_DAP_Disconnect, 0, DAP_OK);
    CHECK(out_used == 0 && in_used == 0, "repeated disconnect safe");
    puts("PASS: native CMSIS-DAP reset and dedicated GPIO regression checks");
    return 0;
}

