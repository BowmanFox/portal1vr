"""Package an existing native Corehub hyena model build and its custom materials."""
import argparse
import hashlib
import json
import re
import struct
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MATDIR = 'materials/models/bowman_corehub'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def mdl_materials(data):
    """Material names stored in a v49 MDL texture table."""
    count, offset = struct.unpack_from('<2i', data, 204)
    names = []
    for i in range(count):
        at = offset + 64 * i
        start = at + struct.unpack_from('<i', data, at)[0]
        names.append(data[start:data.index(0, start)].decode())
    return names


def read_model(folder, stem, suffixes):
    files, checksums = {}, set()
    for suffix, offset in suffixes:
        data = (folder / f'{stem}.{suffix}').read_bytes()
        checksums.add(struct.unpack_from('<I', data, offset)[0])
        if suffix == 'mdl':
            assert data[:4] == b'IDST' and struct.unpack_from('<I', data, 4)[0] == 49
        files[suffix] = data
    assert len(checksums) == 1, f'{stem} component checksums differ'
    return files, checksums.pop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiled-models', type=Path, required=True,
                        help='Directory with player.* and weapons/v_portalgun.*')
    parser.add_argument('--materials', type=Path, required=True,
                        help='Directory containing the custom VMT and VTF files')
    parser.add_argument('--skin-audit', type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads(args.skin_audit.read_text(encoding='utf-8-sig'))
    files = {}

    player, checksum = read_model(args.compiled_models, 'player', [
        ('mdl', 8), ('vvd', 8), ('dx80.vtx', 16), ('dx90.vtx', 16), ('sw.vtx', 16), ('phy', 12)])
    weapon, weapon_checksum = read_model(args.compiled_models / 'weapons', 'v_portalgun', [
        ('mdl', 8), ('vvd', 8), ('dx80.vtx', 16), ('dx90.vtx', 16), ('sw.vtx', 16)])
    families = audit['families']
    assert len(families) == 5 and mdl_materials(player['mdl'])[:len(families[0])] == families[0]

    # Materials of the skin families, plus the hand materials (single-player portal-gun hands;
    # also usable by a hyena v_hands bare-hand model installed by the runtime).
    hands = [m for m in mdl_materials(weapon['mdl']) if (args.materials / f'{m}.vmt').exists()]
    names = sorted({n for family in families for n in family} | set(hands))
    # Single-player shows the hyena's own coat and iris through the same model: the co-op
    # recoloured textures are swapped back in that profile's VMTs.
    sp_map = audit['singleplayer_texture_map']
    for profile in ('bowman_coop', 'bowman_singleplayer'):
        textures = set()
        for name in names:
            assert re.fullmatch(r'[a-zA-Z0-9_]+', name), name
            text = (args.materials / f'{name}.vmt').read_bytes().decode('utf-8-sig')
            if profile == 'bowman_singleplayer':
                for old, new in sp_map.items():
                    text = text.replace(f'models/bowman_corehub/{old}"', f'models/bowman_corehub/{new}"')
            files[f'{profile}/{MATDIR}/{name}.vmt'] = text.encode('utf-8')
            for texture in re.findall(r'"\$(?:basetexture|iris|bumpmap|detail|envmapmask)"\s+"([^"]+)"', text, flags=re.I):
                assert re.fullmatch(r'models/bowman_corehub/[a-zA-Z0-9_]+', texture), texture
                textures.add(texture.rsplit('/', 1)[1])
        for name in sorted(textures):
            files[f'{profile}/{MATDIR}/{name}.vtf'] = (args.materials / f'{name}.vtf').read_bytes()
        for suffix, data in player.items():
            files[f'{profile}/models/player.{suffix}'] = data
    for suffix, data in weapon.items():
        files[f'bowman_singleplayer/models/weapons/v_portalgun.{suffix}'] = data

    gameinfo = '''"GameInfo"
{
 game "Bowman Corehub Co-op"
 title "BOWMAN CO-OP"
 GameData "portal2.fgd"
 FileSystem
 {
  SteamAppId 380
  ToolsAppId 211
  SearchPaths
  {
   Game |gameinfo_path|.
   Game portal2_tempcontent
   Game portal2
   Game portal
   Game hl2
   PLATFORM platform
  }
 }
}
'''
    launcher = '''@echo off
cd /d "%~dp0"
start "" "%~dp0hl2.exe" -game bowman_coop -tempcontent -insecure -windowed -w 1280 -h 720 -novid -condebug +mat_queue_mode 0 +maxplayers 2 +map mp_coop_start
'''
    files['bowman_coop/gameinfo.txt'] = gameinfo.replace('\n', '\r\n').encode()
    files['Launch Bowman Co-op.cmd'] = launcher.replace('\n', '\r\n').encode()
    files['bowman_singleplayer/gameinfo.txt'] = gameinfo.replace('Bowman Corehub Co-op', 'Bowman Corehub Single-player').replace('BOWMAN CO-OP', 'BOWMAN').replace('\n', '\r\n').encode()
    single_launcher = launcher.replace('bowman_coop', 'bowman_singleplayer').replace('+maxplayers 2 +map mp_coop_start', '+maxplayers 1')
    files['Launch Bowman Single-player.cmd'] = single_launcher.replace('\n', '\r\n').encode()
    files['bowman_coop/README.txt'] = (
        'Hyena character assets for the native 2009 Corehub prototype (build 3916).\r\n'
        'Co-op skins recolour the hyena\'s spots and markings blue or orange.\r\n'
        'This package does not include a VR runtime.\r\n'
        'Launch Bowman Co-op.cmd starts the separate model profile on mp_coop_start.\r\n'
        'All maps opened in this profile use these models. The normal launch stays separate.\r\n'
        'The original player_animations.mdl is loaded from your existing installation.\r\n'
        'Facial shape keys are baked at their saved values; no Source flexes are exported.\r\n'
    ).encode()
    files['bowman_singleplayer/README.txt'] = (
        'Hyena character in its own colours, adapted for native Corehub (build 3916).\r\n'
        'Launch Bowman Single-player.cmd, then choose New Game or load a save.\r\n'
        'Includes hyena paws on the portal gun. No VR support or Source facial flexes.\r\n'
        'Co-op colours are available in the separate co-op launch profile.\r\n'
    ).encode()
    package = HERE / 'Bowman_Corehub_Models.zip'
    with zipfile.ZipFile(package, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 8, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    manifest = {
        'kind': 'corehub-native-character-assets', 'character': 'hyena', 'vr_runtime_included': False,
        'model_checksum': checksum, 'singleplayer_weapon_checksum': weapon_checksum,
        'package_sha256': digest(package.read_bytes()),
        'files': [{'path': name, 'sha256': digest(data), 'bytes': len(data)}
                  for name, data in sorted(files.items())],
    }
    (HERE / 'package-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'package': str(package), 'files': len(files),
                      'bytes': package.stat().st_size, 'sha256': manifest['package_sha256']}))


if __name__ == '__main__':
    main()
