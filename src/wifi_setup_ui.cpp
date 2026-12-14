#include "wifi_setup_ui.h"

#include "chat_wifi.h"
#include <lvgl.h>

namespace
{
  enum class Page { Networks, Ssid, Password };
  constexpr size_t kVisibleRows = 5;
  lv_obj_t *panel;
  lv_obj_t *title;
  lv_obj_t *status;
  lv_obj_t *body;
  lv_obj_t *rows[kVisibleRows];
  lv_obj_t *input;
  lv_obj_t *hint;
  Page page = Page::Networks;
  size_t selected = 0;
  String targetSsid;
  String localError;
  chat_wifi::State previousState = chat_wifi::State::Error;
  String previousMessage;

  lv_obj_t *label(lv_obj_t *parent, int height)
  {
    lv_obj_t *obj = lv_label_create(parent);
    lv_obj_set_size(obj, lv_pct(100), height);
    lv_label_set_long_mode(obj, LV_LABEL_LONG_MODE_DOTS);
    return obj;
  }

  void clearInput(bool password)
  {
    lv_textarea_set_text(input, "");
    lv_textarea_set_password_mode(input, password);
    lv_textarea_set_max_length(input, password ? 64 : 32);
    lv_textarea_set_placeholder_text(input, password ? "WLAN-Passwort" : "WLAN-Name (SSID)");
  }

  void render()
  {
    using chat_wifi::State;
    const State state = chat_wifi::state();
    if (state == State::Connected)
    {
      lv_obj_add_flag(panel, LV_OBJ_FLAG_HIDDEN);
      clearInput(false);
      targetSsid = "";
      return;
    }
    lv_obj_remove_flag(panel, LV_OBJ_FLAG_HIDDEN);
    const bool waiting = state == State::Scanning || state == State::Connecting;
    const bool form = !waiting && page != Page::Networks;
    if (form)
    {
      lv_obj_add_flag(body, LV_OBJ_FLAG_HIDDEN);
      lv_obj_remove_flag(input, LV_OBJ_FLAG_HIDDEN);
    }
    else
    {
      lv_obj_remove_flag(body, LV_OBJ_FLAG_HIDDEN);
      lv_obj_add_flag(input, LV_OBJ_FLAG_HIDDEN);
    }
    lv_label_set_text(title, page == Page::Ssid ? "WLAN-Name eingeben" :
                             page == Page::Password && !waiting ? "WLAN-Passwort eingeben" : "WLAN verbinden");
    const String message = localError.length() ? localError :
        (page == Page::Password && !waiting && state != State::Error ? targetSsid : chat_wifi::message());
    lv_label_set_text(status, message.c_str());
    for (lv_obj_t *row : rows) lv_label_set_text(row, "");
    if (waiting)
    {
      lv_label_set_text(rows[0], state == State::Scanning ? "Suche nach WLANs ..." : "Verbindung wird aufgebaut ...");
      lv_label_set_text(hint, state == State::Connecting ? "Esc: abbrechen und WLANs suchen" : "Bitte kurz warten.");
    }
    else if (page == Page::Networks)
    {
      const size_t count = chat_wifi::networkCount();
      if (selected >= count + 2) selected = 0;
      const size_t first = (selected / kVisibleRows) * kVisibleRows;
      for (size_t i = 0; i < kVisibleRows && first + i < count + 2; ++i)
      {
        const size_t index = first + i;
        String text = index == selected ? "> " : "  ";
        if (index < count)
        {
          const chat_wifi::Network &network = chat_wifi::network(index);
          text += network.supported ? (network.open ? "[offen] " : "[PW] ") : "[nicht unterstützt] ";
          text += network.ssid;
        }
        else text += index == count ? "WLAN-Name selbst eingeben" : "Erneut suchen";
        lv_label_set_text(rows[i], text.c_str());
      }
      lv_label_set_text(hint, "Hoch/Runter: wählen   Enter: weiter\nTab: WLAN-Name selbst eingeben");
    }
    else
    {
      lv_label_set_text(hint, page == Page::Password ?
          "Enter: verbinden   Esc: zurück\nShift tippen: groß / Sonderzeichen" :
          "Enter: weiter   Esc: zurück\nShift tippen: groß / Sonderzeichen");
    }
  }

  void showSsid()
  {
    page = Page::Ssid;
    localError = "";
    clearInput(false);
  }

  void showPassword(const String &ssid)
  {
    targetSsid = ssid;
    page = Page::Password;
    localError = "";
    clearInput(true);
  }
}

void wifi_setup_ui::begin()
{
  panel = lv_obj_create(lv_screen_active());
  lv_obj_remove_style_all(panel);
  lv_obj_add_flag(panel, LV_OBJ_FLAG_IGNORE_LAYOUT);
  // The screen has 12 px padding; compensate for its content origin.
  lv_obj_set_pos(panel, -12, -12);
  lv_obj_set_size(panel, 400, 300);
  lv_obj_remove_flag(panel, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_set_style_bg_color(panel, lv_color_white(), 0);
  lv_obj_set_style_bg_opa(panel, LV_OPA_COVER, 0);
  lv_obj_set_style_pad_all(panel, 12, 0);
  lv_obj_set_style_pad_row(panel, 6, 0);
  lv_obj_set_flex_flow(panel, LV_FLEX_FLOW_COLUMN);
  title = label(panel, 22);
  status = label(panel, 40);
  body = lv_obj_create(panel);
  lv_obj_remove_style_all(body);
  lv_obj_set_size(body, lv_pct(100), 0);
  lv_obj_set_flex_grow(body, 1);
  lv_obj_set_flex_flow(body, LV_FLEX_FLOW_COLUMN);
  lv_obj_remove_flag(body, LV_OBJ_FLAG_SCROLLABLE);
  for (lv_obj_t *&row : rows) row = label(body, 22);
  input = lv_textarea_create(panel);
  lv_obj_remove_style_all(input);
  lv_obj_set_size(input, lv_pct(100), 50);
  lv_obj_set_style_border_width(input, 1, 0);
  lv_obj_set_style_border_color(input, lv_color_black(), 0);
  lv_obj_set_style_pad_all(input, 8, 0);
  lv_obj_set_style_anim_duration(input, 0, LV_PART_CURSOR);
  lv_obj_set_style_border_width(input, 1, LV_PART_CURSOR);
  lv_obj_set_style_border_side(input, LV_BORDER_SIDE_LEFT, LV_PART_CURSOR);
  lv_obj_set_style_border_color(input, lv_color_black(), LV_PART_CURSOR);
  lv_obj_add_state(input, LV_STATE_FOCUSED);
  lv_obj_set_style_text_color(input, lv_color_black(), LV_PART_TEXTAREA_PLACEHOLDER);
  lv_obj_set_scrollbar_mode(input, LV_SCROLLBAR_MODE_OFF);
  lv_textarea_set_one_line(input, true);
  lv_textarea_set_password_bullet(input, "*");
  lv_textarea_set_password_show_time(input, 0);
  hint = label(panel, 44);
  clearInput(false);
  chat_wifi::begin();
  update();
}

void wifi_setup_ui::update()
{
  chat_wifi::update();
  const chat_wifi::State state = chat_wifi::state();
  if (state != previousState || previousMessage != chat_wifi::message())
  {
    if (state == chat_wifi::State::Selecting && previousState != state)
    {
      page = Page::Networks;
      selected = 0;
      localError = "";
    }
    if (state == chat_wifi::State::Connected) localError = "";
    previousState = state;
    previousMessage = chat_wifi::message();
    render();
  }
}

bool wifi_setup_ui::active()
{
  return panel && !lv_obj_has_flag(panel, LV_OBJ_FLAG_HIDDEN);
}

void wifi_setup_ui::open()
{
  page = Page::Networks;
  selected = 0;
  localError = "";
  clearInput(false);
  chat_wifi::scan();
  render();
}

bool wifi_setup_ui::handle(const chat_keyboard::Event &event)
{
  using chat_keyboard::Key;
  using chat_wifi::State;
  if (!active()) return false;
  const State state = chat_wifi::state();
  if (state == State::Scanning) return true;
  if (state == State::Connecting)
  {
    if (event.key == Key::Escape) open();
    return true;
  }
  if (event.key == Key::Escape)
  {
    page = Page::Networks;
    localError = "";
    clearInput(false);
  }
  else if (page == Page::Networks)
  {
    const size_t count = chat_wifi::networkCount();
    if (event.key == Key::Up) selected = selected == 0 ? count + 1 : selected - 1;
    else if (event.key == Key::Down) selected = (selected + 1) % (count + 2);
    else if (event.key == Key::Tab) showSsid();
    else if (event.key == Key::Enter)
    {
      localError = "";
      if (selected == count) showSsid();
      else if (selected == count + 1) { open(); return true; }
      else
      {
        const chat_wifi::Network &network = chat_wifi::network(selected);
        if (!network.supported) localError = "Dieses WLAN wird nicht unterstützt. Bitte ein anderes wählen.";
        else if (network.open)
        {
          targetSsid = network.ssid;
          if (!chat_wifi::connect(targetSsid, "")) localError = chat_wifi::message();
        }
        else showPassword(network.ssid);
      }
    }
  }
  else
  {
    localError = "";
    if (event.key == Key::Character)
    {
      const char text[] = {event.character, '\0'};
      lv_textarea_add_text(input, text);
    }
    else if (event.key == Key::Backspace) lv_textarea_delete_char(input);
    else if (event.key == Key::Left) lv_textarea_cursor_left(input);
    else if (event.key == Key::Right) lv_textarea_cursor_right(input);
    else if (event.key == Key::Enter)
    {
      const String value = lv_textarea_get_text(input);
      if (page == Page::Ssid)
      {
        if (!value.length()) localError = "Bitte den WLAN-Namen eingeben.";
        else showPassword(value);
      }
      else
      {
        if (!chat_wifi::connect(targetSsid, value)) localError = chat_wifi::message();
      }
    }
  }
  render();
  return true;
}
