#pragma once
#include "portalcrosshair.h"
#include <cfloat>
#include <cstring>

// Corehub build 3916's crosshair, rebuilt for VR from its client.dll. It uses
// Portal's art, rectangles, colours and bracket placement (PortalCrosshair),
// but CHUDQuickInfo::Paint (client 0x1e0870) fills the brackets differently:
//  - Both portals: the outline (invalid art) of each colour at alpha 150, and
//    the filled (valid) art over it at alpha 255 while that colour's portal
//    exists (m_vecBlue/OrangePortalPos != vec3_invalid). No placability, no
//    last-placed pips (the icon is loaded but never drawn), no holding colour.
//  - One portal: valid and invalid art of that portal's colour, both at 150,
//    on both sides.
//  - Neither portal, another weapon or hud_quickinfo 0: the QuickInfo font's
//    "(" ")" in the HUD colour. That glyph pair is not reproduced here.
// The weapon crosshair is C_WeaponPortalgun::DrawCrosshair (client 0x202070):
// the Crosshairs font "Q" from weapon_portalgun.txt, white below FOV 90 (the
// "zoom" icon falls back to "crosshair"; default_fov is 75), as in Portal.
namespace CorehubCrosshair {
using PortalCrosshair::Image;
using PortalCrosshair::Rgba;
using PortalCrosshair::Sprite;

// DT_WeaponPortalgun RecvProps, client 0x1fe0e9..0x1fe1d7.
namespace Field {
inline constexpr size_t CanFirePortal1 = 0x9c8;    // bool
inline constexpr size_t CanFirePortal2 = 0x9c9;    // bool
inline constexpr size_t BluePortalPos = 0x13a8;    // Vector, vec3_invalid when absent
inline constexpr size_t OrangePortalPos = 0x13b4;  // Vector
inline constexpr size_t End = OrangePortalPos + 12;
}

struct Gun {
    bool canFire1 = false, canFire2 = false;
    bool placed1 = false, placed2 = false;
};

// Vector::operator!= against vec3_invalid (FLT_MAX, FLT_MAX, FLT_MAX).
inline bool Placed(const unsigned char* position)
{
    float v[3];
    std::memcpy(v, position, sizeof(v));
    return v[0] != FLT_MAX || v[1] != FLT_MAX || v[2] != FLT_MAX;
}

inline Gun ReadGun(const unsigned char* weapon)
{
    Gun g;
    g.canFire1 = weapon[Field::CanFirePortal1] != 0;
    g.canFire2 = weapon[Field::CanFirePortal2] != 0;
    g.placed1 = Placed(weapon + Field::BluePortalPos);
    g.placed2 = Placed(weapon + Field::OrangePortalPos);
    return g;
}

// One eye's crosshair at the projected aim point (cx, cy). color1/color2 are
// UTIL_Portal_Color(1/2) for the local player; their alpha is ignored.
// brackets = false is hud_quickinfo 0. Returns the sprite count (at most 9).
inline int Layout(const Gun& gun, Rgba color1, Rgba color2, bool brackets, float cx, float cy, float scale, Sprite out[9])
{
    int n = PortalCrosshair::CenterDots(cx, cy, scale, { 255, 255, 255, 255 }, out);
    if (!brackets || (!gun.canFire1 && !gun.canFire2))
        return n;
    const auto b = PortalCrosshair::PlaceBrackets(cx, cy, scale);
    color1.a = color2.a = 150;
    if (gun.canFire1 && gun.canFire2) {
        out[n++] = { Image::LeftInvalid, b.leftX, b.leftY, b.w, b.h, color1 };
        out[n++] = { Image::RightInvalid, b.rightX, b.rightY, b.w, b.h, color2 };
        if (gun.placed1)
            out[n++] = { Image::LeftValid, b.leftX, b.leftY, b.w, b.h, { color1.r, color1.g, color1.b, 255 } };
        if (gun.placed2)
            out[n++] = { Image::RightValid, b.rightX, b.rightY, b.w, b.h, { color2.r, color2.g, color2.b, 255 } };
        return n;
    }
    const Rgba c = gun.canFire1 ? color1 : color2;
    out[n++] = { Image::LeftValid, b.leftX, b.leftY, b.w, b.h, c };
    out[n++] = { Image::LeftInvalid, b.leftX, b.leftY, b.w, b.h, c };
    out[n++] = { Image::RightValid, b.rightX, b.rightY, b.w, b.h, c };
    out[n++] = { Image::RightInvalid, b.rightX, b.rightY, b.w, b.h, c };
    return n;
}

} // namespace CorehubCrosshair
