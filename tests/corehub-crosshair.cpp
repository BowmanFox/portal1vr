// Corehub crosshair layout: compares CorehubCrosshair::Layout with the draw
// calls of Corehub build 3916's CHUDQuickInfo::Paint (client.dll 0x1e0870)
// at the 1x HUD scale on a 1920x1080 screen.
#include "corehubcrosshair.h"
#include <cfloat>
#include <cstdio>
#include <cstring>

using namespace CorehubCrosshair;
using PortalCrosshair::PortalColor;

static int failures = 0;
static void Check(bool ok, const char* what)
{
    if (!ok) { std::printf("FAIL: %s\n", what); ++failures; }
}
static bool Same(const Rgba& a, int r, int g, int b, int alpha)
{
    return a.r == r && a.g == g && a.b == b && a.a == alpha;
}
static bool At(const Sprite& s, Image image, float x, float y)
{
    return s.image == image && s.x == x && s.y == y && s.w == 44 && s.h == 64;
}

int main()
{
    const float cx = 960, cy = 540;
    // Native: xCenter = 960, yTop = (1080 - 64) / 2 = 508.
    const float lx = 960 - 29, ly = 508 - 11, rx = 960 - 16, ry = 508 + 10;
    Sprite s[9];
    const Rgba blue = PortalColor(1), orange = PortalColor(2);

    // Both portals, only blue placed: two outlines at 150, blue fill at 255.
    Gun both; both.canFire1 = both.canFire2 = true; both.placed1 = true;
    int n = Layout(both, blue, orange, true, cx, cy, 1.0f, s);
    Check(n == 8, "five dots, two outlines and one fill");
    Check(At(s[5], Image::LeftInvalid, lx, ly) && Same(s[5].color, 64, 160, 255, 150), "left outline");
    Check(At(s[6], Image::RightInvalid, rx, ry) && Same(s[6].color, 255, 160, 32, 150), "right outline");
    Check(At(s[7], Image::LeftValid, lx, ly) && Same(s[7].color, 64, 160, 255, 255), "blue fill while the blue portal exists");
    both.placed2 = true;
    n = Layout(both, blue, orange, true, cx, cy, 1.0f, s);
    Check(n == 9 && At(s[8], Image::RightValid, rx, ry) && Same(s[8].color, 255, 160, 32, 255), "orange fill");
    both.placed1 = both.placed2 = false;
    Check(Layout(both, blue, orange, true, cx, cy, 1.0f, s) == 7, "no fill without placed portals");

    // One portal: valid and invalid art of that colour on both sides, all at 150.
    Gun orangeOnly; orangeOnly.canFire2 = true; orangeOnly.placed1 = true;
    n = Layout(orangeOnly, blue, orange, true, cx, cy, 1.0f, s);
    Check(n == 9, "single portal draws four bracket sprites");
    Check(At(s[5], Image::LeftValid, lx, ly) && At(s[6], Image::LeftInvalid, lx, ly)
        && At(s[7], Image::RightValid, rx, ry) && At(s[8], Image::RightInvalid, rx, ry), "single portal draw order");
    for (int i = 5; i < 9; ++i)
        Check(Same(s[i].color, 255, 160, 32, 150), "single portal colour at 150");

    // No portal capability or hud_quickinfo 0: the weapon crosshair only.
    Check(Layout(Gun{}, blue, orange, true, cx, cy, 1.0f, s) == 5, "neither portal: dots only");
    Gun full = both; full.placed1 = true;
    Check(Layout(full, blue, orange, false, cx, cy, 1.0f, s) == 5, "hud_quickinfo 0: dots only");
    for (int i = 0; i < 5; ++i)
        Check(s[i].image == Image::Dot && Same(s[i].color, 255, 255, 255, 255), "white weapon crosshair below FOV 90");

    // Co-op colours from UTIL_Portal_Color arrive with alpha 0; Paint forces 150.
    Rgba team1 = { 10, 20, 30, 0 }, team2 = { 40, 50, 60, 0 };
    n = Layout(both, team1, team2, true, cx, cy, 1.0f, s);
    Check(Same(s[5].color, 10, 20, 30, 150) && Same(s[6].color, 40, 50, 60, 150), "team colours at 150");

    // vec3_invalid is FLT_MAX in every component; any other value is a placed portal.
    unsigned char weapon[Field::End] = {};
    const float invalid[3] = { FLT_MAX, FLT_MAX, FLT_MAX }, placed[3] = { 12.5f, FLT_MAX, -3 };
    std::memcpy(weapon + Field::BluePortalPos, placed, sizeof(placed));
    std::memcpy(weapon + Field::OrangePortalPos, invalid, sizeof(invalid));
    weapon[Field::CanFirePortal1] = 1;
    const Gun read = ReadGun(weapon);
    Check(read.canFire1 && !read.canFire2 && read.placed1 && !read.placed2, "network fields");

    // Portal 1's layout is unchanged by the shared bracket placement.
    PortalCrosshair::Gun p1; p1.canFire1 = p1.canFire2 = true; p1.place1 = 1;
    n = PortalCrosshair::Layout(p1, PortalCrosshair::Pulse{}, cx, cy, 1.0f, s);
    Check(n == 7 && At(s[5], Image::LeftValid, lx, ly) && At(s[6], Image::RightInvalid, rx, ry), "Portal 1 layout");

    if (failures) return 1;
    std::printf("Corehub crosshair layout tests passed.\n");
    return 0;
}
