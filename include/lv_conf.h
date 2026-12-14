#ifndef LV_CONF_H
#define LV_CONF_H

#define LV_COLOR_DEPTH 1
// Allocate UI objects as needed instead of reserving 64 KiB of static DRAM.
// The ESP32 also needs this memory for its Wi-Fi stack.
#define LV_USE_STDLIB_MALLOC LV_STDLIB_CLIB
#define LV_USE_OS LV_OS_NONE
#define LV_USE_FLEX 1
#define LV_USE_GRID 0
#define LV_USE_THEME_DEFAULT 0
#define LV_USE_THEME_SIMPLE 0
#define LV_USE_THEME_MONO 0
#define LV_FONT_MONTSERRAT_14 1
#define LV_FONT_DEFAULT &lv_font_montserrat_14
#define LV_BUILD_EXAMPLES 0
#define LV_BUILD_DEMOS 0

#endif
