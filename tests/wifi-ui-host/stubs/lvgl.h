#pragma once
#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>

struct lv_obj_t
{
  uint32_t flags = 0;
  std::string text;
  std::string placeholder;
  bool password = false;
  uint32_t showTime = 1500;
  uint32_t maxLength = 100000;
  size_t cursor = 0;
};
inline std::vector<lv_obj_t *> objects;
constexpr uint32_t LV_OBJ_FLAG_HIDDEN = 1;
constexpr uint32_t LV_OBJ_FLAG_SCROLLABLE = 2;
constexpr uint32_t LV_OBJ_FLAG_IGNORE_LAYOUT = 4;
constexpr int LV_LABEL_LONG_MODE_DOTS = 0;
constexpr int LV_OPA_COVER = 255;
constexpr int LV_FLEX_FLOW_COLUMN = 0;
constexpr int LV_PART_CURSOR = 1;
constexpr int LV_PART_TEXTAREA_PLACEHOLDER = 2;
constexpr int LV_SCROLLBAR_MODE_OFF = 0;
constexpr int LV_BORDER_SIDE_LEFT = 1;
constexpr int LV_STATE_FOCUSED = 1;
inline lv_obj_t *lv_screen_active() { static lv_obj_t screen; return &screen; }
inline lv_obj_t *lv_obj_create(lv_obj_t *) { auto *obj = new lv_obj_t; objects.push_back(obj); return obj; }
inline lv_obj_t *lv_label_create(lv_obj_t *p) { return lv_obj_create(p); }
inline lv_obj_t *lv_textarea_create(lv_obj_t *p) { return lv_obj_create(p); }
inline int lv_pct(int value) { return value; }
inline int lv_color_white() { return 1; }
inline int lv_color_black() { return 0; }
inline void lv_obj_remove_style_all(lv_obj_t *) {}
inline void lv_obj_add_flag(lv_obj_t *obj, uint32_t flag) { obj->flags |= flag; }
inline void lv_obj_remove_flag(lv_obj_t *obj, uint32_t flag) { obj->flags &= ~flag; }
inline bool lv_obj_has_flag(lv_obj_t *obj, uint32_t flag) { return (obj->flags & flag) != 0; }
inline void lv_obj_set_size(lv_obj_t *, int, int) {}
inline void lv_obj_set_pos(lv_obj_t *, int, int) {}
inline void lv_obj_set_flex_grow(lv_obj_t *, int) {}
inline void lv_obj_set_flex_flow(lv_obj_t *, int) {}
inline void lv_obj_set_scrollbar_mode(lv_obj_t *, int) {}
inline void lv_obj_set_style_bg_color(lv_obj_t *, int, int) {}
inline void lv_obj_set_style_bg_opa(lv_obj_t *, int, int) {}
inline void lv_obj_set_style_pad_all(lv_obj_t *, int, int) {}
inline void lv_obj_set_style_pad_row(lv_obj_t *, int, int) {}
inline void lv_obj_set_style_border_width(lv_obj_t *, int, int) {}
inline void lv_obj_set_style_border_color(lv_obj_t *, int, int) {}
inline void lv_obj_set_style_border_side(lv_obj_t *, int, int) {}
inline void lv_obj_add_state(lv_obj_t *, int) {}
inline void lv_obj_set_style_anim_duration(lv_obj_t *, int, int) {}
inline void lv_obj_set_style_text_color(lv_obj_t *, int, int) {}
inline void lv_label_set_long_mode(lv_obj_t *, int) {}
inline void lv_label_set_text(lv_obj_t *obj, const char *text) { obj->text = text; }
inline void lv_textarea_set_text(lv_obj_t *obj, const char *text) { obj->text = text; obj->cursor = obj->text.size(); }
inline void lv_textarea_set_password_mode(lv_obj_t *obj, bool value) { obj->password = value; }
inline void lv_textarea_set_max_length(lv_obj_t *obj, uint32_t value) { obj->maxLength = value; }
inline void lv_textarea_set_placeholder_text(lv_obj_t *obj, const char *value) { obj->placeholder = value; }
inline void lv_textarea_set_one_line(lv_obj_t *, bool) {}
inline void lv_textarea_set_password_bullet(lv_obj_t *, const char *) {}
inline void lv_textarea_set_password_show_time(lv_obj_t *obj, uint32_t value) { obj->showTime = value; }
inline void lv_textarea_add_text(lv_obj_t *obj, const char *text)
{
  const size_t count = std::min(std::string(text).size(), size_t(obj->maxLength) - obj->text.size());
  obj->text.insert(obj->cursor, text, count);
  obj->cursor += count;
}
inline void lv_textarea_delete_char(lv_obj_t *obj)
{
  if (obj->cursor) obj->text.erase(--obj->cursor, 1);
}
inline void lv_textarea_cursor_left(lv_obj_t *obj) { if (obj->cursor) --obj->cursor; }
inline void lv_textarea_cursor_right(lv_obj_t *obj) { if (obj->cursor < obj->text.size()) ++obj->cursor; }
inline const char *lv_textarea_get_text(lv_obj_t *obj) { return obj->text.c_str(); }
