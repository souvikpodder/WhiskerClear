"""Prepare a private editor project for WhiskerClear, leaving the modkit intact."""

import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path


PATCH_35 = "f194eff303084911bcc81bc0c9f78fb9823278cc"
SCHEMA = "Content/DynamicClasses/Whiskerwood-0.7.216.0.jmap.gz"
MOD = "WhiskerClear"


def patch35_file(project, name):
    if (project / SCHEMA).is_file():
        return (project / name).read_bytes()
    # Also support a 0.7.214 checkout with patch 35 already fetched.
    return subprocess.check_output(["git", "-C", str(project), "show", f"{PATCH_35}:{name}"])


def editor_schema(project):
    # Loom has no arithmetic pins for signed int8. Present just this transient
    # byte as an unsigned pin in the isolated compiler. The offset and width
    # stay unchanged. Clear only accepts heights in the common range 1..127
    # and never writes the signed no-surface sentinel (-1).
    data = json.loads(gzip.decompress(patch35_file(project, SCHEMA)))
    column = data["objects"]["/Script/SystemCore.TerrainCell2D"]
    height, = (p for p in column["properties"] if p["name"] == "SurfaceHeight")
    if (height["type"], height["size"], height["offset"]) != ("Int8Property", 1, 3):
        raise ValueError("Unexpected terrain column layout")
    if "CPF_Transient" not in height["flags"]:
        raise ValueError("Unexpected persistent surface height")
    height.update(type="ByteProperty", enum=None)
    return gzip.compress(json.dumps(data, separators=(",", ":")).encode(), compresslevel=1)


def prepare(project):
    build = project / "Intermediate" / MOD
    source = Path(__file__).resolve().parents[1] / "mod"
    dest = build / "Content" / "Mods" / MOD
    dest.mkdir(parents=True, exist_ok=True)
    for folder in ("Binaries", "Build", "Config", "Plugins", "Source", "Content/Assets", "Content/Splash"):
        shutil.copytree(project / folder, build / folder, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("Intermediate", "Saved"))
    for name in ("Whiskerwood.uproject", "GameInstallDirectory.txt"):
        shutil.copy2(project / name, build / name)
    for path in [*source.glob("*.lm"), source / f"{MOD}.uplugin"]:
        shutil.copy2(path, dest / path.name)

    # WWModCook installs unconditionally. Keep that step in the build directory
    # so -StageOnly and failed builds leave the player's installed mod alone.
    (build / "Config/DefaultEditorPerProjectUserSettings.ini").write_text(
        "[/Script/WWModTools.WWModToolsSettings]\nLauncher=Custom\n"
        f'CustomModsFolder=(Path="{build.as_posix()}/Output")\n',
        encoding="utf-8",
    )
    (build / "AssetRegistry.bin").write_bytes(patch35_file(project, "AssetRegistry.bin"))
    schema = build / SCHEMA
    schema.parent.mkdir(parents=True, exist_ok=True)
    schema.write_bytes(editor_schema(project))
    print(f"Prepared 0.7.216.0 editor project in {build}")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
