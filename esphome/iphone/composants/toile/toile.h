#pragma once
#include <atomic>
#include "esphome/components/display/display.h"

namespace esphome::toile {

class Toile : public display::Display {
 public:
  static constexpr int L = 800, H = 480;
  uint16_t points[L * H]{};              // RGB565
  std::atomic<uint32_t> version{1};      // augmente à chaque morceau dessiné
  std::atomic<uint32_t> lignes[H]{};     // version du dernier dessin sur chaque ligne

  void update() override { this->do_update_(); }
  display::DisplayType get_display_type() override { return display::DISPLAY_TYPE_COLOR; }
  void draw_pixel_at(int x, int y, Color c) override {
    if (x < 0 || y < 0 || x >= L || y >= H) return;
    this->points[y * L + x] = display::ColorUtil::color_to_565(c);
    this->lignes[y] = ++this->version;
  }

 protected:
  int get_width_internal() override { return L; }
  int get_height_internal() override { return H; }
  void draw_pixels_internal(int x0, int y0, int w, int h, const uint8_t *p, display::ColorBitness bits, bool gros, int dx, int dy, int reste) override {
    if (bits != display::COLOR_BITNESS_565 || x0 < 0 || y0 < 0 || x0 + w > L || y0 + h > H) {
      Display::draw_pixels_internal(x0, y0, w, h, p, bits, gros, dx, dy, reste);
      return;
    }
    const int pas = dx + w + reste;
    for (int y = 0; y < h; y++) {
      const uint8_t *s = p + ((y + dy) * pas + dx) * 2;
      uint16_t *d = this->points + (y0 + y) * L + x0;
      for (int x = 0; x < w; x++, s += 2) d[x] = gros ? s[0] << 8 | s[1] : s[1] << 8 | s[0];
    }
    const uint32_t v = this->version + 1;
    for (int y = y0; y < y0 + h; y++) this->lignes[y] = v;
    this->version = v;
  }
};

}  // namespace esphome::toile
