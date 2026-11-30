#include <Arduino.h>
#include "chat_ui.h"

void setup()
{
  Serial.begin(115200);
  chat_ui::begin();
}

void loop()
{
  chat_ui::update();
  delay(5);
}
