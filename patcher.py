#!/usr/bin/env python3
"""Patch cursor-agent để gõ tiếng Việt hoạt động (IME gửi DEL 0x7F + ký tự thay thế)."""

from __future__ import annotations

import os
import platform
import shutil
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

PATCH_MARKER = "/* Vietnamese IME fix */"
DEL_CHAR = chr(127)
LOOP_START = "for(;r<t.length;){const o=t[r];"
END_MARKER = "return void G(r,o,0)}"


def version_sort_key(folder: Path) -> tuple:
    """Sort key for cursor-agent version folders (newest last)."""
    parts = folder.name.split("-")
    try:
        date = tuple(int(x) for x in parts[0].split(".")[:3])
    except ValueError:
        date = (0, 0, 0)

    time = (0, 0, 0)
    if (
        len(parts) >= 4
        and parts[1].isdigit()
        and parts[2].isdigit()
        and parts[3].isdigit()
    ):
        time = (int(parts[1]), int(parts[2]), int(parts[3]))

    return (date, time, folder.name)


def find_cursor_agent_dir() -> Path:
    home = Path.home()
    is_windows = platform.system() == "Windows"

    if is_windows:
        base = Path(os.environ.get("LOCALAPPDATA", "")) / "cursor-agent"
    else:
        base = home / ".local" / "share" / "cursor-agent"
        if not base.exists():
            base = home / ".cursor-agent"

    versions_dir = base / "versions"
    if not versions_dir.exists():
        raise FileNotFoundError(
            f"Không tìm thấy cursor-agent tại {base}.\n"
            "Cài Cursor CLI trước: https://cursor.com/docs/cli"
        )

    candidates = [d for d in versions_dir.iterdir() if d.is_dir()]
    if not candidates:
        raise FileNotFoundError(f"Không có version trong {versions_dir}")

    return max(candidates, key=version_sort_key)


def iter_js_files(version_dir: Path) -> list[Path]:
    index_files = sorted(version_dir.glob("*.index.js"))
    index_set = set(index_files)
    other_files = sorted(f for f in version_dir.glob("*.js") if f not in index_set)
    return index_files + other_files


def find_target_js(version_dir: Path, require_bug=True):
    for js_file in iter_js_files(version_dir):
        try:
            content = js_file.read_text(encoding="utf-8")
        except OSError:
            continue
        if PATCH_MARKER in content:
            return str(js_file), content
        if require_bug and LOOP_START in content:
            return str(js_file), content

    if require_bug:
        raise RuntimeError(
            "Không tìm thấy bug pattern trong cursor-agent.\n"
            "Cursor có thể đã fix hoặc cấu trúc đã thay đổi."
        )
    return None, None


def find_bug_block(content: str) -> tuple[int, int]:
    del_patterns = (
        f'if("{DEL_CHAR}"!==o)',
        'if("\\x7f"!==o)',
        'if("\\u007f"!==o)',
    )

    pattern_start = None
    for dp in del_patterns:
        idx = content.find(dp)
        if idx == -1:
            continue
        loop_start = content.rfind(LOOP_START, max(0, idx - 80), idx)
        if loop_start != -1:
            pattern_start = loop_start
            break

    if pattern_start is None:
        raise RuntimeError("Không tìm thấy bug pattern IME.")

    block_end = content.find(END_MARKER, pattern_start)
    if block_end == -1:
        raise RuntimeError("Không tìm thấy end marker của bug block.")

    return pattern_start, block_end + len(END_MARKER)


def generate_fix() -> str:
    return (
        LOOP_START
        + f'if("{DEL_CHAR}"!==o){{if("\\x1b"!==o)break;n++,r++}}else e++,r++}}'
        + PATCH_MARKER
        + "if(e>0||n>0){"
        + "const _bk=Math.min(e,D);"
        + "let _tx=F.slice(0,D-_bk)+F.slice(D);"
        + "const _off=D-_bk;"
        + "if(n>0){const _es=Math.min(n,_tx.length-_off);"
        + "_es>0&&(_tx=_tx.slice(0,_off)+_tx.slice(_off+_es))}"
        + "const _vn=t.slice(r).replace(/\\x7f/g,\"\");"
        + "if(_vn.length>0){"
        + "const _rep=_vn.includes(\"\\t\")?_vn.replace(/\\t/g,\"  \"):_vn;"
        + "_tx=_tx.slice(0,_off)+_rep+_tx.slice(_off);"
        + "return void G(_tx,_off+_rep.length,0)}"
        + "return void G(_tx,_off,0)}"
    )


def find_latest_backup(file_path: str) -> str | None:
    path = Path(file_path)
    backups = sorted(
        path.parent.glob(f"{path.name}.backup-*"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return str(backups[0]) if backups else None


def parse_path_arg(args: list[str]) -> tuple[str | None, int | None]:
    if "--path" not in args:
        return None, None

    idx = args.index("--path")
    if idx + 1 >= len(args) or args[idx + 1].startswith("-"):
        print("Lỗi: --path cần kèm đường dẫn file.", file=sys.stderr)
        return None, 1

    return args[idx + 1], None


def patch(file_path: str | None = None) -> int:
    if file_path is None:
        version_dir = find_cursor_agent_dir()
        file_path, content = find_target_js(version_dir)
        print(f"-> Version: {version_dir.name}")
    else:
        target = Path(file_path)
        if not target.is_file():
            print(f"Lỗi: File không tồn tại: {file_path}", file=sys.stderr)
            return 1
        content = target.read_text(encoding="utf-8")

    print(f"-> File: {file_path}")

    if PATCH_MARKER in content:
        print("Đã patch trước đó.")
        return 0

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = f"{file_path}.backup-{timestamp}"
    shutil.copy2(file_path, backup_path)
    print(f"   Backup: {backup_path}")

    try:
        block_start, block_end = find_bug_block(content)
        patched = content[:block_start] + generate_fix() + content[block_end:]

        Path(file_path).write_text(patched, encoding="utf-8")

        if PATCH_MARKER not in Path(file_path).read_text(encoding="utf-8"):
            raise RuntimeError("Patch không ghi được vào file.")

        print("\n   Patch thành công! Khởi động lại Cursor CLI (agent).\n")
        return 0

    except Exception as e:
        print(f"\nLỗi: {e}", file=sys.stderr)
        if Path(backup_path).is_file():
            shutil.copy2(backup_path, file_path)
            print("Đã rollback về bản gốc.", file=sys.stderr)
            print(f"Backup giữ tại: {backup_path}", file=sys.stderr)
        return 1


def restore(file_path: str | None = None) -> int:
    if file_path is None:
        version_dir = find_cursor_agent_dir()
        file_path, _ = find_target_js(version_dir, require_bug=False)
        if not file_path:
            print("Không tìm thấy file đã patch.", file=sys.stderr)
            return 1

    backup = find_latest_backup(file_path)
    if not backup:
        print(f"Không tìm thấy backup cho {file_path}", file=sys.stderr)
        return 1

    shutil.copy2(backup, file_path)
    print(f"Đã khôi phục từ: {backup}")
    print("Khởi động lại Cursor CLI (agent).")
    return 0


def show_help() -> None:
    print("Cursor CLI Vietnamese IME Fix")
    print("")
    print("Sử dụng:")
    print("  python patcher.py              Tự động phát hiện và fix")
    print("  python patcher.py --restore    Khôi phục từ backup")
    print("  python patcher.py --path FILE  Fix file cụ thể")
    print("  python patcher.py --help       Hiển thị hướng dẫn")


def main() -> int:
    args = sys.argv[1:]

    if "--help" in args or "-h" in args:
        show_help()
        return 0

    file_path, err = parse_path_arg(args)
    if err is not None:
        return err

    if "--restore" in args:
        return restore(file_path)

    return patch(file_path)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except FileNotFoundError as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        sys.exit(1)
