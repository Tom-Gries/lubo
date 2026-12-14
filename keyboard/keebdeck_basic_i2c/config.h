#pragma once

// Keep matrix scanning and I2C event delivery active with 3.3V power only,
// even if no USB host is attached or a previously attached host suspends.
#define NO_USB_STARTUP_CHECK
