# Đề tài 16: So sánh AES-GCM và ChaCha20-Poly1305

Đồ án môn An toàn thông tin. GV: TS. Lê Quốc Tuấn.

## Thành viên
Võ Hữu Duy | Hiệu năng |
Đinh Lâm Hoàng Tâm | Toàn vẹn |
Bùi Minh Khôi | Nonce và phân tích |

## Môi trường
Môi trường được ghi lại khi phần đóng gói được thực hiện:
- Windows, Python 3.14.3, pytest 9.2.0
- cryptography: 46.0.7

Môi trường thực đo hiệu năng của Hữu Duy được lưu riêng trong
[`results/benchmark/metadata.json`](results/benchmark/metadata.json), không suy ra từ các phiên bản ở trên.

Môi trường thực đo Máy 2 và kiểm thử phần Nonce/phân tích của Bùi Minh Khôi được lưu trong
[`results/benchmark_machine2/metadata.json`](results/benchmark_machine2/metadata.json):
- Windows 11 (`AMD64`), CPU `12th Gen Intel Core i5-12450H` (12 luồng, hỗ trợ AES-NI)
- Python 3.14.7, `cryptography` 51.0.1 (`OpenSSL 4.1.1`), `pytest` 9.2.0, `pandas` 3.1.2, `matplotlib` 3.11.2

## Cài đặt
```
py -m pip install -r requirements.txt
```

## Chạy kiểm thử
```
py -m pytest -v
```
Phần đóng gói ban đầu: 9 ca đạt, log ở `results/test_log.txt`.
Kiểm thử sau khi bổ sung phần hiệu năng: xem `results/benchmark/test_log.txt`.
Kiểm thử toàn bộ dự án sau khi bổ sung phần Nonce: **41 ca đạt** (9 ca `test_packet.py`, 18 ca `test_benchmark.py`, 14 ca `test_nonce.py`).

## Phần hiệu năng — Võ Hữu Duy

Đo AES-256-GCM và ChaCha20-Poly1305 từ **1 KB đến 100 MB**, cả mã hóa và
giải mã/xác thực; so sánh OpenSSL tự chọn tối ưu (`auto`) với chế độ che
AES-NI/PCLMULQDQ/VAES/VPCLMULQDQ (`aes_hw_disabled`, dành cho x86/x64).
`auto` cho phép tăng tốc sẵn có, không ép CPU phải có các tập lệnh này.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/benchmark.py --plot
.\.venv\Scripts\python.exe -m pytest -v
```

Đo mặc định: 10 kích thước, 3 lượt tiến trình độc lập/chế độ, 7 batch/ca/lượt.
KB/MB dùng hệ thập phân; cũng có thể truyền KiB/MiB.

Chạy thử nhanh, lưu ở thư mục riêng để giữ kết quả đầy đủ:

```powershell
.\.venv\Scripts\python.exe src/benchmark.py --sizes 1KB,1MB --runs 1 --samples 3 --output results/benchmark_smoke
```

Trên CPU không phải x86/x64, dùng `--modes auto` và không diễn giải là đã đo tắt tăng tốc.
Nếu máy chỉ có Python launcher, có thể dùng `py` thay cho `python` khi tạo môi trường.

- [Bảng kết quả đầy đủ](results/benchmark/summary.md).
- [Nhận xét số liệu và độ biến động của lần đo](results/benchmark/analysis.md).
- [Số liệu gốc](results/benchmark/raw.csv), [bảng CSV](results/benchmark/summary.csv).
- [Biểu đồ thông lượng và độ trễ](results/benchmark/performance.png).
- [Các phiên bản thư viện đã dùng](results/benchmark/requirements-measured.txt).

Benchmark gọi trực tiếp API AEAD, bao gồm cấp phát đầu ra; không tính tạo khóa,
tạo nonce, tạo dữ liệu, I/O hoặc chi phí định dạng gói `packet.py`.
Mỗi chế độ dùng tiến trình mới để cấu hình OpenSSL có hiệu lực trước khi nạp thư viện.

## Phần Nonce và phân tích — Bùi Minh Khôi

Triển khai quản lý nonce 96-bit (12 byte) theo chuẩn **NIST SP 800-38D** và **RFC 8439**,
kiểm thử hậu quả tái sử dụng nonce, mô phỏng xác suất va chạm ngày sinh có cố định `seed`,
đo hiệu năng đối chiếu trên Máy 2 và vẽ bộ biểu đồ PNG 300 DPI từ dữ liệu CSV.

### Thành phần mã nguồn
- [`src/nonce.py`](src/nonce.py):
  - `CounterNonceManager`: ghép prefix 4 byte cố định theo phiên/nút + bộ đếm 8 byte (`big-endian`) tăng đơn điệu; chặn tuyệt đối tràn/phát lại bằng `NonceExhaustedError`.
  - `RandomNonceManager`: sinh nonce 12 byte bằng CSPRNG (`secrets.token_bytes`), phát cảnh báo `UserWarning` khi chạm ngưỡng (mặc định 80%) và chặn khi vượt ngưỡng xoay vòng khóa (mặc định 2^32 theo NIST SP 800-38D).
  - Các hàm `tinh_xac_suat_va_cham`, `mo_phong_va_cham_nonce` và `xuat_csv_va_cham_nonce` để tính xác suất lý thuyết 96-bit và chạy mô phỏng Monte Carlo với `seed=42`.
- [`tests/test_nonce.py`](tests/test_nonce.py): 12 hàm (14 ca kiểm thử `pytest`) gồm unit test 2 bộ quản lý nonce, tích hợp trực tiếp với `src/packet.py`, kiểm chứng xác suất ngày sinh 96-bit & tính tái tạo theo `seed=42`, và chứng minh thực nghiệm $C_1 \oplus C_2 = P_1 \oplus P_2$ khi tái sử dụng `(key, nonce)` trên cả `AESGCM` và `ChaCha20Poly1305`.
- [`scripts/plot.py`](scripts/plot.py): đọc CSV từ `results/` bằng `pandas` và xuất biểu đồ PNG 300 DPI vào `figures/` bằng `matplotlib` (hỗ trợ cờ `--use-sample` để chạy thử với dữ liệu mẫu khi chưa có file đo thật).

### Lệnh chạy tái tạo kết quả (trong `.venv`)

```powershell
# 1. Xuất dữ liệu mô phỏng va chạm nonce (16/20/24-bit, seed=42)
.\.venv\Scripts\python.exe src/nonce.py

# 2. Chạy đo hiệu năng đối chiếu trên Máy 2 (lưu riêng, không ghi đè Máy 1)
.\.venv\Scripts\python.exe src/benchmark.py --output results/benchmark_machine2 --plot

# 3. Vẽ bộ biểu đồ 300 DPI (tự động gồm so sánh Máy 1 vs Máy 2)
.\.venv\Scripts\python.exe scripts/plot.py

# 4. (Tùy chọn) Vẽ riêng bộ biểu đồ 300 DPI cho Máy 2
.\.venv\Scripts\python.exe scripts/plot.py --machine1-dir results/benchmark_machine2 --output-dir figures/machine2

# 5. (Tùy chọn) Chạy thử plot.py bằng dữ liệu CSV mẫu giả lập
.\.venv\Scripts\python.exe scripts/plot.py --use-sample --output-dir .pytest_tmp/sample_figures
```

### Kết quả thực nghiệm & biểu đồ 300 DPI
- Mô phỏng va chạm nonce (`seed=42`): [`results/nonce_collision.csv`](results/nonce_collision.csv).
- Dữ liệu đo Máy 2 (`Intel Core i5-12450H`): [bảng tổng hợp](results/benchmark_machine2/summary.md), [số liệu gốc](results/benchmark_machine2/raw.csv), [bảng CSV](results/benchmark_machine2/summary.csv), [metadata phần cứng/thư viện](results/benchmark_machine2/metadata.json), [biểu đồ performance Máy 2](results/benchmark_machine2/performance.png).
- Bộ biểu đồ PNG 300 DPI phục vụ báo cáo:
  - [Thông lượng theo kích thước gói (log-scale, ±1 SD)](figures/throughput_by_size.png)
  - [Độ trễ toàn dải và góc nhìn gói nhỏ 1 KB – 64 KB](figures/latency_by_size.png)
  - [So sánh bật/tắt tăng tốc phần cứng và hệ số tăng tốc](figures/hw_accel_comparison.png)
  - [So sánh Máy 1 (`i5-12450HX`) vs Máy 2 (`i5-12450H`)](figures/machine_comparison.png)
  - [Xác suất va chạm nonce ngẫu nhiên (mô phỏng & lý thuyết 96-bit)](figures/nonce_collision.png)
  - Bộ biểu đồ 300 DPI riêng cho Máy 2 nằm trong thư mục `figures/machine2/`.

## Định dạng gói
| Trường | Độ dài (byte) |
|---|---|
| version | 1 |
| alg_id (1 = AES-256-GCM, 2 = ChaCha20-Poly1305) | 1 |
| aad_len | 4 |
| nonce | 12 |
| AAD | theo aad_len |
| bản mã | bằng bản rõ |
| thẻ | 16 |

## Dữ liệu mẫu
Tạo trực tiếp trong `tests/test_packet.py`, không dùng dữ liệu thật.

## Hoàn nguyên
Chương trình kiểm thử không thay đổi cấu hình hệ thống. Có thể xóa `.pytest_cache` và `__pycache__`.

## Giới hạn
- Vector chuẩn mới kiểm tra ChaCha20-Poly1305 (RFC 8439), chưa có cho AES-GCM.
- Mô phỏng va chạm nonce chạy trên không gian thu nhỏ (16/20/24-bit) bằng `random.Random(seed=42)` để tái tạo kết quả; không gian chuẩn 96-bit được đánh giá bằng công thức lý thuyết. Khi sinh nonce thật, `RandomNonceManager` chỉ sử dụng CSPRNG (`secrets.token_bytes`).
- Cả hai máy đo (`i5-12450HX` và `i5-12450H`) đều là x86-64 có AES-NI; kịch bản không có tăng tốc AES được kiểm chứng qua cờ `OPENSSL_ia32cap` (`aes_hw_disabled`), chưa đo trên phần cứng vật lý thiếu AES-NI (như ARMv7/MCU) và không đo tấn công kênh kề vật lý.
