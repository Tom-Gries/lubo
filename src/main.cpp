#include <Arduino.h>
#include "chat_api.h"
#include "chat_keyboard.h"
#include "chat_wifi.h"
#include "lubo_ui.h"

void setup()
{
  Serial.begin(115200);
  chat_keyboard::begin();
  lubo_ui::begin();
  // Restore the cache before the first frame; WLAN connects during its transfer.
  chat_api::begin();
  chat_wifi::begin();
  lubo_ui::showInitialScreen();
}

void loop()
{
  chat_wifi::update();
  chat_api::update();
  lubo_ui::update();
  delay(5);
}
