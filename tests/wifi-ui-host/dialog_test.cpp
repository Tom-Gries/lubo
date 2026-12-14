#include <cassert>
#include <iostream>
#include <vector>
#include "chat_wifi.h"

namespace fake_wifi
{
  chat_wifi::State state = chat_wifi::State::Scanning;
  String message = "Suche";
  std::vector<chat_wifi::Network> networks;
  String attemptedSsid;
  String attemptedPassword;
  unsigned attempts = 0;
  void set(chat_wifi::State value, const char *text) { state = value; message = text; }
}
namespace chat_wifi
{
  void begin() { fake_wifi::set(State::Scanning, "Suche"); }
  void update() {}
  void scan() { fake_wifi::set(State::Scanning, "Suche"); }
  bool connect(const String &name, const String &password)
  {
    if (password.length() > 0 && password.length() < 8)
    {
      fake_wifi::message = "Passwort zu kurz";
      return false;
    }
    fake_wifi::attemptedSsid = name;
    fake_wifi::attemptedPassword = password;
    ++fake_wifi::attempts;
    fake_wifi::set(State::Connecting, "Verbindung wird hergestellt");
    return true;
  }
  State state() { return fake_wifi::state; }
  const String &message() { return fake_wifi::message; }
  size_t networkCount() { return fake_wifi::networks.size(); }
  const Network &network(size_t index) { return fake_wifi::networks.at(index); }
  String ssid() { return fake_wifi::attemptedSsid; }
}

// Test the production dialog, including its private page state and LVGL calls.
#include "../../src/wifi_setup_ui.cpp"

static void press(chat_keyboard::Key key) { assert(wifi_setup_ui::handle({key, 0})); }
static void type(const char *text)
{
  for (; *text; ++text) assert(wifi_setup_ui::handle({chat_keyboard::Key::Character, *text}));
}

int main()
{
  using chat_keyboard::Key;
  using chat_wifi::State;
  wifi_setup_ui::begin();
  assert(wifi_setup_ui::active());
  assert(lv_obj_has_flag(input, LV_OBJ_FLAG_HIDDEN));
  fake_wifi::networks = {{"Privat", -40, false, true}, {"Gast", -60, true, true},
                         {"Firma", -80, false, false}};
  fake_wifi::set(State::Selecting, "WLAN auswaehlen");
  wifi_setup_ui::update();
  assert(page == Page::Networks && rows[0]->text.find("Privat") != std::string::npos);
  press(Key::Enter);
  assert(page == Page::Password && input->password && input->showTime == 0);
  type("short");
  press(Key::Enter);
  wifi_setup_ui::update();
  assert(page == Page::Password && input->text == "short");
  assert(status->text == "Passwort zu kurz");
  assert(fake_wifi::attempts == 0);
  type("enough");
  press(Key::Enter);
  assert(fake_wifi::state == State::Connecting);
  assert(fake_wifi::attemptedSsid == "Privat" && fake_wifi::attemptedPassword == "shortenough");
  wifi_setup_ui::update();
  fake_wifi::set(State::Error, "Falsches Passwort");
  wifi_setup_ui::update();
  assert(page == Page::Password && input->password && status->text == "Falsches Passwort");
  press(Key::Backspace);
  type("!");
  press(Key::Enter);
  wifi_setup_ui::update();
  assert(fake_wifi::attemptedPassword == "shortenoug!");
  fake_wifi::set(State::Connected, "Verbunden");
  wifi_setup_ui::update();
  assert(!wifi_setup_ui::active() && input->text.empty());
  assert(!wifi_setup_ui::handle({Key::Character, 'x'}));
  fake_wifi::set(State::Connecting, "Wiederverbinden");
  wifi_setup_ui::update();
  assert(wifi_setup_ui::active());
  press(Key::Escape);
  assert(fake_wifi::state == State::Scanning);
  fake_wifi::set(State::Selecting, "WLAN auswaehlen");
  wifi_setup_ui::update();
  press(Key::Down);
  press(Key::Enter);
  assert(fake_wifi::attemptedSsid == "Gast" && fake_wifi::attemptedPassword.length() == 0);
  press(Key::Escape);
  fake_wifi::set(State::Selecting, "WLAN auswaehlen");
  wifi_setup_ui::update();
  press(Key::Down);
  press(Key::Down);
  const unsigned beforeUnsupported = fake_wifi::attempts;
  press(Key::Enter);
  assert(fake_wifi::attempts == beforeUnsupported && localError.length() > 0);
  press(Key::Tab);
  type("Versteckt");
  press(Key::Enter);
  assert(page == Page::Password && targetSsid == "Versteckt" && input->text.empty());
  type("password9");
  press(Key::Enter);
  assert(fake_wifi::attemptedSsid == "Versteckt");
  std::cout << "PASS: WLAN dialog scan, selection, masked input, validation, retry, reconnect, open/manual networks\n";
  for (auto *obj : objects) delete obj;
}
