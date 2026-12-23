// scenes.hpp - design system, timeline and easing helpers for the demo video.
// All animation is driven by frame_index / kFps; never by wall-clock time.
#pragma once

#include <algorithm>
#include <array>
#include <cmath>

#include "raylib.h"

namespace demo {

// ---------------------------------------------------------------- video spec
inline constexpr int kWidth = 1280;
inline constexpr int kHeight = 720;
inline constexpr int kFps = 60;
inline constexpr double kDt = 1.0 / 60.0;
inline constexpr double kTotalSeconds = 105.0;
inline constexpr int kTotalFrames = 6300;  // 105 s * 60 fps
inline constexpr int kTestFrames = 120;    // 2 s pipe test
static_assert(kTotalFrames == static_cast<int>(kTotalSeconds * kFps));

// ---------------------------------------------------------------- palette
inline constexpr Color kBg = {0x0B, 0x0F, 0x17, 0xFF};       // #0B0F17 canvas
inline constexpr Color kSurface = {0x14, 0x1B, 0x28, 0xFF};  // #141B28 card/panel
inline constexpr Color kGreen = {0x22, 0xC5, 0x5E, 0xFF};    // #22C55E guarded
inline constexpr Color kRed = {0xEF, 0x44, 0x44, 0xFF};      // #EF4444 legacy
inline constexpr Color kAmber = {0xF5, 0x9E, 0x0B, 0xFF};    // #F59E0B gap
inline constexpr Color kBlue = {0x3B, 0x82, 0xF6, 0xFF};     // #3B82F6 architecture
inline constexpr Color kText = {0xE5, 0xE7, 0xEB, 0xFF};     // primary text
inline constexpr Color kTextDim = {0x94, 0xA3, 0xB8, 0xFF};  // secondary text

// ---------------------------------------------------------------- assets
inline constexpr const char* kFontRegular = "C:\\Windows\\Fonts\\segoeui.ttf";
inline constexpr const char* kFontBold = "C:\\Windows\\Fonts\\segoeuib.ttf";
inline constexpr const char* kFontMono = "C:\\Windows\\Fonts\\consola.ttf";
inline constexpr int kFontBaseSize = 64;  // rasterised size; scaled down when drawn

// ---------------------------------------------------------------- layout
inline constexpr float kMargin = 64.0f;
inline constexpr float kTopBarH = 56.0f;      // persistent brand bar
inline constexpr float kTimelineH = 44.0f;    // persistent bottom timeline
inline constexpr float kTransition = 0.40f;   // seconds of fade at each scene edge
inline constexpr float kTitleIn = 0.70f;      // title card ease-in duration
inline constexpr float kCardRadius = 0.08f;  // DrawRectangleRounded roundness
inline constexpr int kCardSegments = 12;

// ---------------------------------------------------------------- timeline
struct Scene {
    int id;
    const char* name;      // short chip label
    const char* title;     // title card heading
    const char* subtitle;  // title card sub line (no metrics in chrome)
    float t_start;  // seconds, inclusive
    float t_end;    // seconds, exclusive
    constexpr float duration() const { return t_end - t_start; }
    constexpr bool contains(float t) const { return t >= t_start && t < t_end; }
};

// Placeholder split of the 105 s; final timings come with the script (V1+).
inline constexpr std::array<Scene, 6> kScenes = {{
    {0, "INTRO", "Flow Guard (Mizan)", "An independent guard in front of the signing gateway", 0.0f, 8.0f},
    {1, "PROBLEM", "The problem", "Signing requests that bypass approvals", 8.0f, 25.0f},
    {2, "ARCHITECTURE", "Architecture", "State machine | provenance | circuit breaker | HOLD-only AI", 25.0f, 45.0f},
    {3, "ATTACKS", "Legacy vs guarded", "The same attack, replayed through the guard", 45.0f, 75.0f},
    {4, "RESULTS", "Measured results", "Scenarios, metrics and disclosed gaps", 75.0f, 97.0f},
    {5, "OUTRO", "Contained, not catastrophic", "Flow Guard (Mizan)", 97.0f, 105.0f},
}};
static_assert(kScenes.back().t_end == static_cast<float>(kTotalSeconds));

// ---------------------------------------------------------------- easing
constexpr float clamp01(float x) { return x < 0.0f ? 0.0f : (x > 1.0f ? 1.0f : x); }
constexpr float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }
constexpr float lerpf(float a, float b, float u) { return a + (b - a) * u; }

constexpr float smoothstep(float e0, float e1, float x) {
    const float u = clamp01((x - e0) / (e1 - e0));
    return u * u * (3.0f - 2.0f * u);
}

constexpr float ease_in_out_cubic(float u) {
    u = clamp01(u);
    if (u < 0.5f) return 4.0f * u * u * u;
    const float v = -2.0f * u + 2.0f;
    return 1.0f - v * v * v / 2.0f;
}

// Normalised progress of t through [a, b], clamped to [0, 1].
constexpr float progress(float t, float a, float b) { return clamp01((t - a) / (b - a)); }

inline Color fade(Color c, float alpha) {
    c.a = static_cast<unsigned char>(std::lround(clamp01(alpha) * c.a));
    return c;
}

inline float time_of(int frame_index) { return static_cast<float>(frame_index) / kFps; }

// Scene active at time t (last scene for t >= end).
inline const Scene& scene_at(float t) {
    for (const Scene& s : kScenes)
        if (s.contains(t)) return s;
    return kScenes.back();
}

// Frame-exact first frame of a scene.
constexpr int first_frame(const Scene& s) { return static_cast<int>(s.t_start * kFps + 0.5f); }

static_assert([] {
    for (size_t i = 1; i < kScenes.size(); ++i)
        if (kScenes[i].t_start != kScenes[i - 1].t_end) return false;
    return kScenes.front().t_start == 0.0f;
}(), "scenes must tile [0, kTotalSeconds) without gaps");

}  // namespace demo
