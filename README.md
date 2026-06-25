# cursor-cli-vietnamese-fix

Patch tạm cho lỗi gõ tiếng Việt trong Cursor CLI (`agent` / `cursor-agent`).

Bộ gõ kiểu OpenKey, EVKey, Unikey, PHTV... thường gửi chuỗi `DEL (0x7F)` rồi ký tự thay thế. Cursor CLI hiện chỉ xử lý phần xóa, không chèn chữ mới — kết quả là mất ký tự khi gõ.

> **Lưu ý:** Đây là workaround không chính thức, sửa trực tiếp file JS do Cursor cài. Mỗi lần CLI tự update có thể cần chạy lại patcher. Dùng trên máy cá nhân, tự chịu trách nhiệm.

## Yêu cầu

- Python 3.8+
- Đã cài và chạy Cursor CLI ít nhất một lần (để có thư mục `cursor-agent`)

## Cài nhanh

**Windows (PowerShell):**

```powershell
git clone https://github.com/ZeroLTV/cursor-cli-vietnamese-fix.git
cd cursor-cli-vietnamese-fix
.\install.ps1
```

**macOS / Linux:**

```bash
git clone https://github.com/ZeroLTV/cursor-cli-vietnamese-fix.git
cd cursor-cli-vietnamese-fix
chmod +x install.sh
./install.sh
```

Hoặc chỉ chạy patcher:

```bash
python3 patcher.py
```

## Sau khi Cursor CLI update

Cursor ghi đè bản `cursor-agent` mới → chạy lại:

```bash
python3 patcher.py
```

## Lệnh patcher

```bash
python3 patcher.py              # tự tìm bản cursor-agent mới nhất và patch
python3 patcher.py --restore    # khôi phục từ backup gần nhất
python3 patcher.py --path FILE  # patch file JS cụ thể
python3 patcher.py --help
```

## File bị sửa

| OS | Đường dẫn |
|---|---|
| Windows | `%LOCALAPPDATA%\cursor-agent\versions\<version>\*.index.js` |
| Linux | `~/.local/share/cursor-agent/versions/<version>/` |
| macOS | thường giống Linux |

Backup được lưu cạnh file gốc: `*.backup-YYYYMMDD-HHMMSS`.

## Khôi phục

```bash
python3 patcher.py --restore
```

## License

MIT — xem [LICENSE](LICENSE).
