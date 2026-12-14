# The following five lines of boilerplate have to be in your project's
# CMakeLists in this exact order for cmake to work correctly
cmake_minimum_required(VERSION 3.5)

# This checkout is the ESP32-S3 CMSIS-DAP build.  The Arduino example in src/
# remains a separate PlatformIO application and is not included by ESP-IDF.
set(IDF_TARGET "esp32s3" CACHE STRING "Bridge MCU")
if(NOT IDF_TARGET STREQUAL "esp32s3")
    message(FATAL_ERROR "This bridge configuration requires IDF_TARGET=esp32s3")
endif()
if(NOT DEFINED SDKCONFIG_DEFAULTS)
    set(SDKCONFIG_DEFAULTS "sdkconfig.defaults;sdkconfig.defaults.esp32s3;sdkconfig.swd.defaults")
endif()

include($ENV{IDF_PATH}/tools/cmake/project.cmake)

# Upstream PR #40 documents incompatible dedicated-GPIO turnaround changes in
# IDF >=5.4. Pin the researched 5.3 release instead of silently using latest.
if(NOT "${IDF_VERSION_MAJOR}.${IDF_VERSION_MINOR}.${IDF_VERSION_PATCH}" STREQUAL "5.3.6")
    message(FATAL_ERROR "Use ESP-IDF v5.3.6 for this bridge (upstream SWD issue #40).")
endif()

project(bridge)

if(NOT CONFIG_DEBUG_PROBE_IFACE_SWD)
    message(FATAL_ERROR "Select CMSIS-DAP SWD; a stale JTAG sdkconfig cannot build this target.")
endif()
