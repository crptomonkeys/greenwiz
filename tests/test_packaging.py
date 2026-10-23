import shutil
import tarfile
import zipfile
from pathlib import Path

import uv_build
from pytest import MonkeyPatch


def test_distributions_exclude_private_configuration(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    root = Path(__file__).resolve().parents[1]
    for name in ("pyproject.toml", "README.md", "LICENSE"):
        shutil.copy2(root / name, tmp_path / name)
    package = tmp_path / "greenwiz"
    utils = package / "utils"
    utils.mkdir(parents=True)
    (package / "__init__.py").touch()
    (utils / "settings.py").write_text("DEFAULT = 1\n")
    private_names = {"settings_priv.py", "credentials.json", "token.json", "token.pickle", ".env", ".env.local"}
    for name in private_names:
        (utils / name).write_text("private test fixture\n")
    for path in (package / "logs" / "private.log", package / "res" / "tmp" / "private.json"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("private test fixture\n")
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "dist"
    output.mkdir()
    wheel = output / uv_build.build_wheel(str(output))
    source = output / uv_build.build_sdist(str(output))
    with zipfile.ZipFile(wheel) as archive:
        wheel_files = archive.namelist()
    with tarfile.open(source) as archive:
        source_files = archive.getnames()
    for files in (wheel_files, source_files):
        assert any(name.endswith("greenwiz/utils/settings.py") for name in files)
        assert not any(Path(name).name in private_names for name in files)
        assert not any("/logs/" in name or "/res/tmp/" in name for name in files)
