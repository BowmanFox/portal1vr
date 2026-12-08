// Portal crosshair layout: compares PortalCrosshair::Layout with the formulas of
// Portal's CHUDQuickInfo::Paint (client.dll 0x22fad0) at the 1x HUD scale.
// With an argument, prints every sprite as CSV for previews.
#include "portalcrosshair.h"
#include <cstdio>
#include <cstdlib>
#include <cmath>

using namespace PortalCrosshair;

static int failures = 0;
static void Check(bool ok, const char* what)
{
    if (!ok) { std::printf("FAIL: %s\n", what); ++failures; }
}
static bool Same(const Rgba& a, int r, int g, int b, int alpha)
{
    return a.r == r && a.g == g && a.b == b && a.a == alpha;
}

struct V { float x, y, z; };

int main(int argc, char** argv)
{
    const float cx = 960, cy = 540;
    Sprite s[9];
    Gun both; both.canFire1 = both.canFire2 = true; both.lastFired = 1; both.place1 = 1; both.place2 = 0;
    Pulse pulse;
    for (int i = 0; i < 30; ++i) UpdatePulse(pulse, both, 1.0f / 60.0f);

    int n = Layout(both, pulse, cx, cy, 1.0f, s);
    Check(n == 8 || n == 9, "five dots plus two brackets and at least one last-placed pip");
    // Brackets: game x = xCenter - W*0.64, y = yTop - H*0.17; yTop = (ScrH - 64)/2.
    const Sprite& left = s[5];
    const Sprite& right = s[6];
    Check(left.image == Image::LeftValid && right.image == Image::RightInvalid, "placability selects valid/invalid art");
    Check(left.x == 960 - 29 && left.y == 508 - 11, "left bracket position (960-44*0.64, 508-64*0.17)");
    Check(right.x == 960 - 16 && right.y == 508 + 10, "right bracket position (960-44*0.35, 508+64*0.17)");
    Check(Same(left.color, 64, 160, 255, 150) && Same(right.color, 255, 160, 32, 150), "portal colors at alpha 150");
    Check(s[7].image == Image::LastPlaced && s[7].x == 960 - 52 && s[7].y == 508, "last-placed pip left of center (W*1.85)");
    Check(s[7].color.a >= 128, "last-fired pip pulses between 128 and 255");

    // Pulse: up at 600/s to 255, reflect, then down at 300/s and hold at 128.
    Pulse p; Gun g = both;
    UpdatePulse(p, g, 0.5f);
    Check(p.alpha[0] == 255.0f - (300.0f - 255.0f) && !p.countingUp[0], "pulse reflects at 255");
    UpdatePulse(p, g, 1.0f);
    Check(p.alpha[0] == 128.0f, "pulse settles at 128");
    g.lastFired = 2; UpdatePulse(p, g, 0.1f);
    Check(p.alpha[0] == 98.0f && p.countingUp[0] && p.alpha[1] == 60.0f, "switching portals fades the old pip and raises the new");

    // Only portal 1: right bracket clones portal 1, no pips.
    Gun one; one.canFire1 = true; one.place1 = 0.9f;
    n = Layout(one, Pulse{}, cx, cy, 1.0f, s);
    Check(n == 7 && s[6].image == Image::RightValid && Same(s[6].color, 64, 160, 255, 150), "single portal clones color and placability");

    // Holding an object: both brackets UTIL_Portal_Color(0), both invalid.
    Gun hold = both; hold.holding = true; hold.place2 = 1;
    n = Layout(hold, Pulse{}, cx, cy, 1.0f, s);
    Check(s[5].image == Image::LeftInvalid && s[6].image == Image::RightInvalid
        && Same(s[5].color, 242, 202, 167, 150) && Same(s[6].color, 242, 202, 167, 150), "holding colors and invalid art");

    // No portals: only the weapon crosshair dots.
    Check(Layout(Gun{}, Pulse{}, cx, cy, 1.0f, s) == 5, "no brackets without portal capability");

    // Scale: the 1080p reference maps to 1x; eye pixels per view tangent set the size.
    Check(std::abs(EyeScale(1440.0f, 75.0f, 1.0f) - 1.0f) < 0.001f, "4:3 1080p at fov 75 is the 1x reference");

    // Projection: a point straight ahead lands at the eye center.
    float sx, sy;
    const V o{0, 0, 0}, f{1, 0, 0}, r{0, -1, 0}, u{0, 0, 1};
    Check(Project(V{100, 0, 0}, o, f, r, u, 90.0f, 1.0f, 1000, 1000, sx, sy) && std::abs(sx - 500) < 0.01f
        && std::abs(sy - 500) < 0.01f, "center projection");
    Check(Project(V{100, -100, 0}, o, f, r, u, 90.0f, 1.0f, 1000, 1000, sx, sy) && std::abs(sx - 1000) < 0.01f,
        "right edge at 45 degrees with 90 degree fov");
    Check(!Project(V{-100, 0, 0}, o, f, r, u, 90.0f, 1.0f, 1000, 1000, sx, sy), "behind the eye is rejected");

    if (argc > 1) {
        Gun preview = both; preview.place2 = std::atof(argv[1]);
        preview.holding = argc > 2 && std::atoi(argv[2]);
        Pulse pp; pp.alpha[0] = 200; pp.alpha[1] = 0;
        n = Layout(preview, pp, 128, 128, 1.0f, s);
        for (int i = 0; i < n; ++i)
            std::printf("%d,%g,%g,%g,%g,%d,%d,%d,%d\n", int(s[i].image), s[i].x, s[i].y, s[i].w, s[i].h,
                s[i].color.r, s[i].color.g, s[i].color.b, s[i].color.a);
    }
    if (failures) return 1;
    if (argc <= 1) std::printf("Portal crosshair layout tests passed.\n");
    return 0;
}
