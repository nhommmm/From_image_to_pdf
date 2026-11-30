# From Nhom To PDF

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-22C55E)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)
![Offline](https://img.shields.io/badge/Network-100%25%20Offline-0F172A)

Ứng dụng desktop Windows tối giản, tốc độ cao giúp chuyển đổi hàng loạt ảnh sang PDF và đổi định dạng ảnh — chạy **100% offline**, không kết nối mạng, không thu thập dữ liệu.

---

## Cam kết 100% Offline

- Mã nguồn ứng dụng (`main.py`, `core/`, `workers/`, `ui/`) **không import** bất kỳ thư viện mạng nào (`requests`, `urllib`, `urllib3`, `httpx`, `aiohttp`, `socket`, `http`, `ftplib`, `smtplib`, `telnetlib`, `xmlrpc`, `ssl`, `webbrowser`, `PySide6.QtNetwork`, `PySide6.QtWebEngine*`).
- Không có telemetry, analytics, kiểm tra cập nhật tự động hay gửi tệp ra ngoài máy.
- Có bài kiểm thử AST tự động trong `tests/test_converter.py` (`test_offline_no_network_imports_and_core_no_pyside6`) quét toàn bộ mã nguồn dự án để chứng minh không có import mạng bị cấm và lớp `core/` hoàn toàn tách biệt khỏi `PySide6`.

---

## Tính năng chính

- **Giao diện Dark Mode hiện đại (PySide6 / Qt6)**: hỗ trợ High-DPI, hiển thị icon riêng trên cửa sổ, Start Menu và Taskbar Windows.
- **Kéo-thả linh hoạt**: kéo nhiều file ảnh hoặc cả thư mục từ Windows Explorer (quét đệ quy, tự bỏ trùng lặp) và kéo thả trực tiếp trong danh sách để sắp xếp thứ tự.
- **Ảnh sang PDF**:
  - Gộp nhiều ảnh thành 1 tệp PDF hoặc xuất mỗi ảnh thành 1 tệp PDF riêng.
  - Khổ giấy: `Vừa khít theo ảnh gốc (Auto)`, `A4 Dọc`, `A4 Ngang` (tự căn giữa trang, giữ nguyên tỷ lệ).
  - Chất lượng: `Lossless` hoặc `Nén JPEG (60–95%)`.
- **Đổi định dạng ảnh hàng loạt**:
  - Hỗ trợ đích: `JPG`, `PNG`, `WEBP`, `BMP`, `TIFF`, `ICO` (tự thu nhỏ tối đa `256×256` giữ tỷ lệ cho ICO).
  - Thanh trượt `Quality` (1–100) cho `JPG`/`WEBP`.
  - Thu nhỏ theo chiều rộng tối đa (giữ tỷ lệ, **không phóng to** ảnh nhỏ hơn).
- **Xử lý bền vững mọi edge case**:
  - Chuẩn hóa kênh màu `RGBA`/`LA`/`P`/`CMYK` sang nền trắng khi xuất JPG/PDF.
  - Tự xoay theo EXIF Orientation (`ImageOps.exif_transpose`).
  - Hỗ trợ ảnh `.heic`/`.heif` qua `pillow-heif`, ảnh động GIF (lấy khung đầu), đường dẫn tiếng Việt có dấu.
  - Đọc/xử lý an toàn từng tệp (bắt `DecompressionBomb`, file hỏng), ghi nguyên tử qua tệp tạm, hỗ trợ `Hủy` giữa chừng không để lại file dở, tự đánh số `_1`, `_2` khi trùng tên.

---

## Ảnh chụp màn hình

> *Lưu ý: Các ảnh dưới đây được chụp tự động bằng Qt ở chế độ `QT_QPA_PLATFORM=offscreen`, nên font chữ có thể hơi khác nhẹ so với bản hiển thị trực tiếp trên Windows Desktop.*

### 1. Tab Ảnh sang PDF
![Ảnh sang PDF](docs/screenshots/01-image-to-pdf.png)

### 2. Tab Đổi định dạng ảnh hàng loạt
![Đổi định dạng ảnh](docs/screenshots/02-convert-format.png)

### 3. Tiến trình & Nhật ký xử lý
![Tiến trình và nhật ký](docs/screenshots/03-progress.png)

---

## Chạy từ mã nguồn

Yêu cầu **Python 3.11+** trên Windows:

```powershell
git clone https://github.com/nhommmm/From_image_to_pdf.git
cd From_image_to_pdf
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

---

## Đóng gói & Cài đặt như phần mềm Windows

1. Cài đặt dependencies đóng gói (chỉ cần làm 1 lần):
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   ```
2. Chạy script đóng gói và cài đặt (không cần quyền Admin):
   ```cmd
   build_and_install.bat
   ```
   Ứng dụng sẽ được build bằng `PyInstaller --onedir --windowed` và cài vào:
   - Thư mục cài đặt: `%LOCALAPPDATA%\Programs\FromNhomToPDF\FromNhomToPDF.exe`
   - Shortcut: Start Menu (`Programs`) và Desktop (`From Nhom To PDF.lnk`).

---

## Chạy kiểm thử (Tests)

```powershell
set QT_QPA_PLATFORM=offscreen
.\.venv\Scripts\python.exe -m pytest -v
```

Kiểm thử bao gồm: chuyển đổi các hệ màu (`RGBA`, `LA`, `P`, `CMYK`), EXIF Orientation, tên tiếng Việt có dấu, PDF khổ A4, ảnh GIF động, file hỏng/DecompressionBomb, đặt tên chống trùng trong cùng lượt chạy, hủy giữa chừng không để lại file tạm, quét AST chứng minh 100% offline, và kiểm thử UI/Worker với Qt offscreen.

---

## Cấu trúc thư mục

```text
From_image_to_pdf/
├── .github/workflows/ci.yml
├── assets/
│   └── app_icon.ico
├── core/
│   ├── __init__.py
│   └── converter.py
├── docs/
│   └── screenshots/
│       ├── 01-image-to-pdf.png
│       ├── 02-convert-format.png
│       └── 03-progress.png
├── scripts/
│   ├── create_shortcuts.ps1
│   ├── generate_icon.py
│   └── take_screenshots.py
├── tests/
│   ├── conftest.py
│   ├── test_converter.py
│   └── test_ui_worker.py
├── ui/
│   ├── __init__.py
│   └── main_window.py
├── workers/
│   ├── __init__.py
│   └── convert_worker.py
├── build_and_install.bat
├── uninstall_app.bat
├── main.py
├── requirements.txt
├── requirements-dev.txt
├── LICENSE
└── README.md
```

---

## Lưu ý

- **Cảnh báo SmartScreen / Windows Defender**: Vì tệp thực thi `.exe` được đóng gói cục bộ và chưa ký số (Code Signing Certificate), Windows SmartScreen hoặc Defender có thể hiển thị cảnh báo trong lần mở đầu tiên. Bạn có thể chọn **More info → Run anyway** hoặc tự build trực tiếp từ mã nguồn bằng `build_and_install.bat`.
- **Gỡ cài đặt**: Chạy `uninstall_app.bat` để đóng tiến trình (nếu đang chạy), xóa `%LOCALAPPDATA%\Programs\FromNhomToPDF` và gỡ các shortcut ở Start Menu & Desktop.

---

## Tác giả

**Nguyễn Đình Hữu Minh**
- GitHub: [https://github.com/nhommmm](https://github.com/nhommmm)

Phát hành theo giấy phép [MIT](LICENSE).
