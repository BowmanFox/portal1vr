#pragma once
#include <cmath>
#include <cstdint>
#include <cstring>

// Portal 1's crosshair, rebuilt for VR from the Steam client.dll:
//  - CHUDQuickInfo::Paint (client 0x22fad0): the blue/orange brackets and the
//    last-placed pips, sprites/hud/portal_crosshairs, colors UTIL_Portal_Color
//    (client 0x23a450), alpha 150 and the 128..255 last-placed pulse.
//  - C_WeaponPortalgun::DrawCrosshair (client 0x24de50): the weapon crosshair,
//    HalfLife2 font "Q" (five dots), drawn white.
// The quickinfo "crosshair" icon (sprites/qi_center 0,0,40,40) is a black
// region of an additive texture and draws nothing, so it is not reproduced.
namespace PortalCrosshair {

struct Rgba { unsigned char r, g, b, a; };

// UTIL_Portal_Color(0/1/2): holding an object, portal 1, portal 2.
inline Rgba PortalColor(int portal)
{
    switch (portal) {
    case 1: return { 64, 160, 255, 255 };
    case 2: return { 255, 160, 32, 255 };
    default: return { 242, 202, 167, 255 };
    }
}

// C_WeaponPortalgun network fields (DT_WeaponPortalgun RecvProps, verified
// in the Steam client.dll registration code at 0x24a2e2..0x24a368).
namespace Field {
inline constexpr size_t CanFirePortal1 = 0x930;   // bool
inline constexpr size_t CanFirePortal2 = 0x931;   // bool
inline constexpr size_t LastFiredPortal = 0x934;  // int
inline constexpr size_t OpenProngs = 0x938;       // bool, set while holding an object
inline constexpr size_t CanPlacePortal1 = 0x93c;  // float
inline constexpr size_t CanPlacePortal2 = 0x940;  // float
}

struct Gun {
    bool canFire1 = false, canFire2 = false, holding = false;
    int lastFired = 0;
    float place1 = 0.0f, place2 = 0.0f;
};

inline Gun ReadGun(const unsigned char* weapon)
{
    Gun g;
    g.canFire1 = weapon[Field::CanFirePortal1] != 0;
    g.canFire2 = weapon[Field::CanFirePortal2] != 0;
    std::memcpy(&g.lastFired, weapon + Field::LastFiredPortal, sizeof(int));
    g.holding = weapon[Field::OpenProngs] != 0;
    std::memcpy(&g.place1, weapon + Field::CanPlacePortal1, sizeof(float));
    std::memcpy(&g.place2, weapon + Field::CanPlacePortal2, sizeof(float));
    return g;
}

// CHUDQuickInfo members 0x188 (float[2]) and 0x190 (bool[2]).
struct Pulse {
    float alpha[2] = { 0.0f, 0.0f };
    bool countingUp[2] = { true, true };
};

// The per-frame part of CHUDQuickInfo::Paint (absoluteframetime = dt).
inline void UpdatePulse(Pulse& p, const Gun& g, float dt)
{
    if (!(g.canFire1 && g.canFire2))
        return;
    const float speed = 300.0f;
    const int i = g.lastFired == 2 ? 1 : 0;
    if (p.countingUp[i]) {
        p.alpha[i] += dt * speed * 2.0f;
        if (p.alpha[i] > 255.0f) {
            p.countingUp[i] = false;
            p.alpha[i] = 255.0f - (p.alpha[i] - 255.0f);
        }
    } else {
        p.alpha[i] -= dt * speed;
        if (p.alpha[i] < 128.0f)
            p.alpha[i] = 128.0f;
    }
    p.alpha[1 - i] -= dt * speed;
    if (p.alpha[1 - i] < 0.0f)
        p.alpha[1 - i] = 0.0f;
    p.countingUp[1 - i] = true;
}

enum class Image { LeftValid, LeftInvalid, RightValid, RightInvalid, LastPlaced, Dot };

// scripts/mod_textures.txt rectangles in the 256x64 portal_crosshairs texture.
struct Rect { int x, y, w, h; };
inline Rect Source(Image image)
{
    switch (image) {
    case Image::LeftInvalid: return { 2, 0, 44, 64 };
    case Image::RightInvalid: return { 50, 0, 44, 64 };
    case Image::LeftValid: return { 98, 0, 44, 64 };
    case Image::RightValid: return { 146, 0, 44, 64 };
    case Image::LastPlaced: return { 194, 0, 28, 64 };
    default: return { 0, 0, 1, 1 };
    }
}
inline constexpr int TextureWidth = 256, TextureHeight = 64;

struct Sprite {
    Image image;
    float x, y, w, h; // eye-target pixels
    Rgba color;
};

// The HalfLife2 "Q" glyph at the font's 40 px cell (Crosshairs, yres < 1600),
// relative to the screen center: center dot 2 px above it, side dots 9.5 px
// left/right, top/bottom dots 7.3/7.1 px from the center dot.
struct DotOffset { float x, y; };
inline constexpr DotOffset Dots[5] = {
    { 0.0f, -2.0f }, { -9.5f, -2.0f }, { 9.5f, -2.0f }, { 0.0f, -9.3f }, { 0.0f, 5.1f }
};

// The weapon crosshair glyph, five dots around (cx, cy). Writes out[0..4].
inline int CenterDots(float cx, float cy, float scale, Rgba color, Sprite out[5])
{
    const float dot = scale < 1.0f ? 1.0f : std::floor(scale + 0.5f);
    int n = 0;
    for (const auto& d : Dots)
        out[n++] = { Image::Dot, std::floor(cx + d.x * scale - dot * 0.5f + 0.5f),
            std::floor(cy + d.y * scale - dot * 0.5f + 0.5f), dot, dot, color };
    return n;
}

// Bracket placement of CHUDQuickInfo::Paint, identical in Portal (client
// 0x22fad0) and Corehub build 3916 (client 0x1e0870): yTop = cy - H/2, the
// left bracket at (x - W*0.64, yTop - H*0.17), the right at (x - W*0.35, yTop + H*0.17).
struct Brackets {
    float x, top, w, h;
    float leftX, leftY, rightX, rightY;
};
inline Brackets PlaceBrackets(float cx, float cy, float scale)
{
    Brackets b;
    b.w = 44.0f * scale;
    b.h = 64.0f * scale;
    b.top = std::floor(cy - b.h * 0.5f);
    b.x = std::floor(cx);
    b.leftX = std::floor(b.x - b.w * 0.64f);
    b.leftY = std::floor(b.top - b.h * 0.17f);
    b.rightX = std::floor(b.x - b.w * 0.35f);
    b.rightY = std::floor(b.top + b.h * 0.17f);
    return b;
}

// One eye's crosshair. (cx, cy) is the projected aim point and scale converts
// Portal's 1x HUD pixels to eye-target pixels. Returns the sprite count.
inline int Layout(const Gun& gun, const Pulse& pulse, float cx, float cy, float scale, Sprite out[9])
{
    // CHudCrosshair: the weapon crosshair glyph, white.
    int n = CenterDots(cx, cy, scale, { 255, 255, 255, 255 }, out);

    // CHUDQuickInfo: no bracket when neither portal can be fired.
    if (!gun.canFire1 && !gun.canFire2)
        return n;

    bool place[2] = { gun.place1 > 0.5f, gun.place2 > 0.5f };
    Rgba c1 = PortalColor(1), c2 = PortalColor(2);
    c1.a = c2.a = 150;
    Rgba last1 = PortalColor(1), last2 = PortalColor(2);
    last1.a = last2.a = 128;
    if (gun.canFire1 && gun.canFire2) {
        if (gun.lastFired != 0) {
            last1.a = static_cast<unsigned char>(pulse.alpha[0]);
            last2.a = static_cast<unsigned char>(pulse.alpha[1]);
        } else {
            last1.a = last2.a = 0;
        }
    } else if (!gun.canFire1) {
        c1 = c2;
        last1.a = last2.a = 0;
        place[0] = place[1];
    } else {
        c2 = c1;
        last1.a = last2.a = 0;
        place[1] = place[0];
    }
    if (gun.holding) {
        c1 = c2 = PortalColor(0);
        c1.a = c2.a = 150;
        place[0] = place[1] = false;
    }

    const Brackets b = PlaceBrackets(cx, cy, scale);
    const float lw = 28.0f * scale;
    out[n++] = { place[0] ? Image::LeftValid : Image::LeftInvalid, b.leftX, b.leftY, b.w, b.h, c1 };
    out[n++] = { place[1] ? Image::RightValid : Image::RightInvalid, b.rightX, b.rightY, b.w, b.h, c2 };
    if (last1.a)
        out[n++] = { Image::LastPlaced, std::floor(b.x - lw * 1.85f), b.top, lw, b.h, last1 };
    if (last2.a)
        out[n++] = { Image::LastPlaced, std::floor(b.x + lw * 0.75f), b.top, lw, b.h, last2 };
    return n;
}

// Portal's 1x HUD at its default fov 75 (4:3 horizontal, Hor+) on a 1080-line
// display: 540 / (tan(37.5 deg) * 3/4) pixels per unit of view tangent.
inline constexpr float ReferencePixelsPerTangent = 938.4f;

inline float EyeScale(float eyeWidth, float horizontalFovDegrees, float userScale)
{
    const float tanHalf = std::tan(horizontalFovDegrees * 0.5f * 3.14159265358979f / 180.0f);
    if (!(tanHalf > 0.0f) || !(eyeWidth > 0.0f))
        return 0.0f;
    return userScale * (eyeWidth * 0.5f / tanHalf) / ReferencePixelsPerTangent;
}

// Projects a world point with a symmetric Source view (fov is horizontal).
// forward/right/up come from AngleVectors on the view angles.
template <class V>
inline bool Project(const V& point, const V& origin, const V& forward, const V& right, const V& up,
    float horizontalFovDegrees, float aspect, float width, float height, float& sx, float& sy)
{
    const float dx = point.x - origin.x, dy = point.y - origin.y, dz = point.z - origin.z;
    const float z = dx * forward.x + dy * forward.y + dz * forward.z;
    if (!(z > 1.0f))
        return false;
    const float x = dx * right.x + dy * right.y + dz * right.z;
    const float y = dx * up.x + dy * up.y + dz * up.z;
    const float tanX = std::tan(horizontalFovDegrees * 0.5f * 3.14159265358979f / 180.0f);
    const float tanY = tanX / aspect;
    if (!(tanX > 0.0f) || !(tanY > 0.0f))
        return false;
    sx = (x / z / tanX + 1.0f) * 0.5f * width;
    sy = (1.0f - y / z / tanY) * 0.5f * height;
    return sx > -width && sx < 2.0f * width && sy > -height && sy < 2.0f * height;
}

} // namespace PortalCrosshair
