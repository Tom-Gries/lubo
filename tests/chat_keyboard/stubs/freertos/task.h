#pragma once
#include <freertos/FreeRTOS.h>
using TaskHandle_t = void *;
inline int xTaskCreate(void (*)(void *), const char *, unsigned, void *,
                       unsigned, TaskHandle_t *task)
{
  *task = reinterpret_cast<void *>(1);
  return pdPASS;
}
inline void vTaskDelay(unsigned) {}
