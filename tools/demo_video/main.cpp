// main.cpp - deterministic raylib renderer piping raw RGBA frames into FFmpeg.
// Usage: demo_video.exe <--test|--preview-chrome|--preview-v2|--full> [-o out.mp4]
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "chrome.hpp"
#include "raylib.h"
#include "rlgl.h"
#include "scenes.hpp"

using namespace demo;

namespace {

using DrawFn = void (*)(const Fonts&, int);

struct Mode {
    const char* flag;
    const char* default_out;
    int frames;
    DrawFn draw;
    bool stills;  // export per-scene PNG stills for review
};

Font load_font(const char* path) {
    Font f = LoadFontEx(path, kFontBaseSize, nullptr, 0);
    if (f.texture.id == 0) {
        std::fprintf(stderr, "error: failed to load font %s\n", path);
        std::exit(1);
    }
    GenTextureMipmaps(&f.texture);
    SetTextureFilter(f.texture, TEXTURE_FILTER_TRILINEAR);
    return f;
}

// 2-second pipe test frame (V0): everything derived from frame_index.
void draw_test_frame(const Fonts& fonts, int frame_index) {
    const float t = time_of(frame_index);
    const float total = static_cast<float>(kTestFrames) / kFps;
    ClearBackground(kBg);

    const float in = ease_in_out_cubic(progress(t, 0.0f, 0.6f));
    const Rectangle card = {kMargin, lerpf(kHeight + 20.0f, 180.0f, in),
                            kWidth - 2.0f * kMargin, 360.0f};
    DrawRectangleRounded(card, kCardRadius, kCardSegments, kSurface);

    draw_text(fonts.bold, "Flow Guard - pipe test", card.x + 40, card.y + 40, 48, fade(kText, in));
    draw_text(fonts.regular, "raylib -> RenderTexture2D -> rawvideo RGBA -> ffmpeg libx264",
              card.x + 40, card.y + 110, 26, fade(kTextDim, in));

    char buf[96];
    std::snprintf(buf, sizeof buf, "frame %04d / %d   t = %6.3f s", frame_index, kTestFrames, t);
    draw_text(fonts.mono, buf, card.x + 40, card.y + 170, 28, kText);

    const Color swatches[] = {kGreen, kRed, kAmber, kBlue};
    for (int i = 0; i < 4; ++i) {
        const float a = smoothstep(0.4f + 0.15f * i, 0.7f + 0.15f * i, t);
        DrawRectangleRounded({card.x + 40 + i * 90.0f, card.y + 230, 70, 40}, 0.3f, 8,
                             fade(swatches[i], a));
    }

    const float p = clamp01(t / total);
    const Rectangle bar = {card.x + 40, card.y + card.height - 40, card.width - 80, 8};
    DrawRectangleRec(bar, kBg);
    DrawRectangleRec({bar.x, bar.y, bar.width * p, bar.height}, kBlue);
}

const Mode kModes[] = {
    {"--test", "docs/test_pipe.mp4", kTestFrames, draw_test_frame, false},
    {"--preview-chrome", "docs/preview_chrome.mp4", kTotalFrames, draw_chrome_frame, true},
};

// Review stills: mid-point of every scene plus one frame inside each transition.
std::vector<int> still_frames() {
    std::vector<int> f;
    for (const Scene& s : kScenes) {
        f.push_back(static_cast<int>((s.t_start + s.duration() / 2.0f) * kFps));
        if (s.id > 0) f.push_back(first_frame(s) - static_cast<int>(kTransition * kFps / 2));
    }
    return f;
}

bool contains(const std::vector<int>& v, int x) {
    for (int e : v)
        if (e == x) return true;
    return false;
}

}  // namespace

int main(int argc, char** argv) {
    std::string flag;
    std::string out;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "-o") == 0 && i + 1 < argc) {
            out = argv[++i];
        } else {
            flag = argv[i];
        }
    }

    const Mode* mode = nullptr;
    for (const Mode& m : kModes)
        if (flag == m.flag) mode = &m;
    if (!mode) {
        if (flag == "--preview-v2" || flag == "--full") {
            std::fprintf(stderr, "mode %s not implemented yet (later phase)\n", flag.c_str());
        } else {
            std::fprintf(stderr,
                         "usage: demo_video <--test|--preview-chrome|--preview-v2|--full> [-o out.mp4]\n");
        }
        return 2;
    }
    if (out.empty()) out = mode->default_out;
    const int frames = mode->frames;
    const std::vector<int> stills = mode->stills ? still_frames() : std::vector<int>{};
    const std::string stills_dir = "tools/demo_video/build/stills";
    if (!stills.empty()) MakeDirectory(stills_dir.c_str());

    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(kWidth, kHeight, "demo_video");
    if (!IsWindowReady()) {
        std::fprintf(stderr, "error: raylib window init failed\n");
        return 1;
    }

    Fonts fonts{load_font(kFontRegular), load_font(kFontBold), load_font(kFontMono)};
    RenderTexture2D rt = LoadRenderTexture(kWidth, kHeight);

    // Render textures read back bottom-up (OpenGL), hence -vf vflip.
    char cmd[1024];
    std::snprintf(cmd, sizeof cmd,
                  "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgba -s %dx%d -r %d -i - "
                  "-vf vflip -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p "
                  "-movflags +faststart \"%s\"",
                  kWidth, kHeight, kFps, out.c_str());
    FILE* pipe = _popen(cmd, "wb");  // binary mode: no \n -> \r\n translation
    if (!pipe) {
        std::fprintf(stderr, "error: could not start ffmpeg\n");
        return 1;
    }

    const size_t frame_bytes = static_cast<size_t>(kWidth) * kHeight * 4;
    int rc = 0;
    for (int frame_index = 0; frame_index < frames; ++frame_index) {
        BeginTextureMode(rt);
        // Standard alpha blend for RGB, but keep destination alpha opaque so the
        // read-back frame (video and PNG stills) never carries partial alpha.
        rlSetBlendFactorsSeparate(RL_SRC_ALPHA, RL_ONE_MINUS_SRC_ALPHA, RL_ONE, RL_ONE, RL_FUNC_ADD,
                                  RL_FUNC_ADD);
        BeginBlendMode(BLEND_CUSTOM_SEPARATE);
        mode->draw(fonts, frame_index);
        EndBlendMode();
        EndTextureMode();

        Image img = LoadImageFromTexture(rt.texture);
        if (img.format != PIXELFORMAT_UNCOMPRESSED_R8G8B8A8 || img.width != kWidth ||
            img.height != kHeight) {
            std::fprintf(stderr, "error: unexpected readback format at frame %d\n", frame_index);
            UnloadImage(img);
            rc = 1;
            break;
        }
        const size_t written = std::fwrite(img.data, 1, frame_bytes, pipe);
        if (written == frame_bytes && contains(stills, frame_index)) {
            Image still = ImageCopy(img);
            ImageFlipVertical(&still);
            char path[256];
            std::snprintf(path, sizeof path, "%s/frame_%04d.png", stills_dir.c_str(), frame_index);
            ExportImage(still, path);
            UnloadImage(still);
        }
        UnloadImage(img);
        if (written != frame_bytes) {
            std::fprintf(stderr, "error: short write at frame %d\n", frame_index);
            rc = 1;
            break;
        }
        if (frame_index % 600 == 0) std::printf("frame %d / %d\n", frame_index, frames);
    }

    const int ff = _pclose(pipe);
    if (ff != 0) {
        std::fprintf(stderr, "error: ffmpeg exited with %d\n", ff);
        rc = 1;
    }

    UnloadRenderTexture(rt);
    UnloadFont(fonts.regular);
    UnloadFont(fonts.bold);
    UnloadFont(fonts.mono);
    CloseWindow();
    if (rc == 0) std::printf("wrote %d frames -> %s\n", frames, out.c_str());
    return rc;
}
