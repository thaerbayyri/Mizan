// chrome.hpp - persistent video chrome: brand bar, scene title cards, transitions, timeline.
// Pure drawing functions of (fonts, frame_index); no state, no clocks.
#pragma once

#include <cstdio>

#include "raylib.h"
#include "scenes.hpp"

namespace demo {

struct Fonts {
    Font regular{};
    Font bold{};
    Font mono{};
};

inline void draw_text(const Font& f, const char* s, float x, float y, float size, Color c) {
    DrawTextEx(f, s, {x, y}, size, size * 0.02f, c);
}

inline float text_width(const Font& f, const char* s, float size) {
    return MeasureTextEx(f, s, size, size * 0.02f).x;
}

// Accent colour per scene (fonts are ASCII-only: keep all strings ASCII).
inline Color accent_for(int scene_id) {
    switch (scene_id) {
        case 1: return kRed;    // problem
        case 3: return kAmber;  // legacy vs guarded
        case 4: return kGreen;  // results
        default: return kBlue;  // intro, architecture, outro
    }
}

// 0 at a scene edge, 1 once fully faded in; video edges fade too.
inline float scene_visibility(const Scene& s, float t) {
    const float in = smoothstep(s.t_start, s.t_start + kTransition, t);
    const float out = 1.0f - smoothstep(s.t_end - kTransition, s.t_end, t);
    return in < out ? in : out;
}

inline void format_timecode(char* buf, size_t n, int frame_index) {
    const int sec = frame_index / kFps;
    std::snprintf(buf, n, "%02d:%02d.%02d", sec / 60, sec % 60, frame_index % kFps);
}

inline void draw_background() {
    ClearBackground(kBg);
    const Color grid = fade(kSurface, 0.55f);
    for (int x = 0; x <= kWidth; x += 64) DrawLine(x, 0, x, kHeight, grid);
    for (int y = 0; y <= kHeight; y += 64) DrawLine(0, y, kWidth, y, grid);
}

inline void draw_top_bar(const Fonts& fonts, const Scene& s) {
    DrawRectangle(0, 0, kWidth, static_cast<int>(kTopBarH), kSurface);
    DrawRectangle(0, static_cast<int>(kTopBarH) - 1, kWidth, 1, fade(kBlue, 0.35f));

    DrawRectangleRounded({24, 16, 24, 24}, 0.3f, 6, kBlue);
    draw_text(fonts.bold, "MIZAN", 60, 13, 26, kText);
    draw_text(fonts.regular, "|  Flow Guard", 60 + text_width(fonts.bold, "MIZAN", 26) + 12, 15,
              22, kTextDim);

    char chip[64];
    std::snprintf(chip, sizeof chip, "%02d / %02d   %s", s.id + 1,
                  static_cast<int>(kScenes.size()), s.name);
    const float w = text_width(fonts.mono, chip, 18) + 28;
    const Color ac = accent_for(s.id);
    const Rectangle r = {kWidth - 24 - w, 14, w, 28};
    DrawRectangleRounded(r, 0.5f, 8, fade(ac, 0.18f));
    DrawRectangleRoundedLinesEx(r, 0.5f, 8, 1.0f, fade(ac, 0.6f));
    draw_text(fonts.mono, chip, r.x + 14, r.y + 5, 18, ac);
}

inline void draw_title_card(const Fonts& fonts, const Scene& s, float t) {
    const float u = ease_in_out_cubic(progress(t, s.t_start, s.t_start + kTitleIn));
    const float body_top = kTopBarH;
    const float body_h = kHeight - kTopBarH - kTimelineH;
    const float w = 960.0f, h = 220.0f;
    const Rectangle card = {(kWidth - w) / 2.0f, body_top + (body_h - h) / 2.0f + (1.0f - u) * 28.0f,
                            w, h};
    DrawRectangleRounded(card, kCardRadius, kCardSegments, fade(kSurface, u));
    const Color ac = accent_for(s.id);
    DrawRectangleRounded({card.x, card.y + 24, 6, card.height - 48}, 1.0f, 4, fade(ac, u));

    const float tw = text_width(fonts.bold, s.title, 52);
    draw_text(fonts.bold, s.title, card.x + (w - tw) / 2.0f, card.y + 52, 52, fade(kText, u));
    const float sw = text_width(fonts.regular, s.subtitle, 26);
    draw_text(fonts.regular, s.subtitle, card.x + (w - sw) / 2.0f, card.y + 128, 26,
              fade(kTextDim, u));
}

inline void draw_timeline(const Fonts& fonts, int frame_index, float t) {
    const float y0 = kHeight - kTimelineH;
    DrawRectangle(0, static_cast<int>(y0), kWidth, static_cast<int>(kTimelineH), kSurface);
    DrawRectangle(0, static_cast<int>(y0), kWidth, 1, fade(kBlue, 0.35f));

    char now[16], total[16], tc[40];
    format_timecode(now, sizeof now, frame_index);
    format_timecode(total, sizeof total, kTotalFrames);
    std::snprintf(tc, sizeof tc, "%s / %s", now, total);
    draw_text(fonts.mono, tc, 24, y0 + 12, 18, kText);

    const float x0 = 24 + text_width(fonts.mono, "00:00.00 / 00:00.00", 18) + 24;
    const float x1 = kWidth - 24.0f;
    const float gap = 4.0f;
    const float usable = (x1 - x0) - gap * (kScenes.size() - 1);
    float x = x0;
    for (const Scene& s : kScenes) {
        const float w = usable * s.duration() / static_cast<float>(kTotalSeconds);
        const Rectangle seg = {x, y0 + 19, w, 6};
        DrawRectangleRec(seg, kBg);
        const float p = progress(t, s.t_start, s.t_end);
        if (p > 0.0f) {
            const Color ac = accent_for(s.id);
            DrawRectangleRec({seg.x, seg.y, seg.width * p, seg.height},
                             s.contains(t) ? ac : fade(ac, 0.45f));
        }
        x += w + gap;
    }
}

// Full chrome frame; `body` placeholder is the scene title card (scene content lands in V2).
inline void draw_chrome_frame(const Fonts& fonts, int frame_index) {
    const float t = time_of(frame_index);
    const Scene& s = scene_at(t);
    draw_background();
    draw_title_card(fonts, s, t);

    // Fade the body (not the chrome) through the canvas colour at scene edges.
    const float vis = scene_visibility(s, t);
    if (vis < 1.0f)
        DrawRectangle(0, static_cast<int>(kTopBarH), kWidth,
                      static_cast<int>(kHeight - kTopBarH - kTimelineH), fade(kBg, 1.0f - vis));

    draw_top_bar(fonts, s);
    draw_timeline(fonts, frame_index, t);
}

}  // namespace demo
