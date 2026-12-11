"""一键打包干净的标准上交平台 ZIP 压缩包（保存于 D 盘项目根目录）。

特点：
    - 自动排除 `.git/`、`__pycache__/`、`.launcher_runtime/`、临时锁文件 `~$*` 与旧压缩包；
    - 完整包含根目录启动器、`01_老师阅卷_作品成品与文档/`（含 6 页网站、Word、PPT、Excel、图集）、
      `app/`、`src/`、`data/`、`docs/`、`outputs/` 与 `README.md`；
    - 打包后自动执行 `zipfile.testzip()` CRC 完整性校验，确保上传零损坏。
"""

from __future__ import annotations

import zipfile
from pathlib import Path

from src.config import PROJECT_ROOT

OUTPUT_ZIP = PROJECT_ROOT / "02_一键上交平台压缩包_直接上传.zip"

EXCLUDE_DIRS = {".git", "__pycache__", ".launcher_runtime", ".venv", "venv", ".idea", ".vscode"}
EXCLUDE_PREFIXES = ("~$",)
EXCLUDE_SUFFIXES = (".pyc", ".pyo", ".tmp", ".log", ".zip")


def build_submission_zip() -> Path:
    file_count = 0
    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(PROJECT_ROOT.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(PROJECT_ROOT)
            if any(part in EXCLUDE_DIRS for part in rel.parts):
                continue
            if path.name.startswith(EXCLUDE_PREFIXES) or path.suffix.lower() in EXCLUDE_SUFFIXES:
                continue
            zf.write(path, arcname=str(rel))
            file_count += 1

    # CRC 完整性校验
    with zipfile.ZipFile(OUTPUT_ZIP, "r") as zf:
        bad = zf.testzip()
        assert bad is None, f"ZIP 校验发现损坏条目: {bad}"

    size_mb = OUTPUT_ZIP.stat().st_size / (1024 * 1024)
    print(f"[OK] 已打包标准上交压缩包: {OUTPUT_ZIP} ({size_mb:.2f} MB, 共 {file_count} 个文件, CRC 校验 100% 通过)")
    return OUTPUT_ZIP


if __name__ == "__main__":
    build_submission_zip()
