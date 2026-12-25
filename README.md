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

- [Lý thuyết, phương pháp đo và giới hạn](docs/hieu_nang_huu_duy.md).
- [Bảng kết quả đầy đủ](results/benchmark/summary.md).
- [Nhận xét số liệu và độ biến động của lần đo](results/benchmark/analysis.md).
- [Số liệu gốc](results/benchmark/raw.csv), [bảng CSV](results/benchmark/summary.csv).
- [Biểu đồ thông lượng và độ trễ](results/benchmark/performance.png).
- [Các phiên bản thư viện đã dùng](results/benchmark/requirements-measured.txt).

Benchmark gọi trực tiếp API AEAD, bao gồm cấp phát đầu ra; không tính tạo khóa,
tạo nonce, tạo dữ liệu, I/O hoặc chi phí định dạng gói `packet.py`.
Mỗi chế độ dùng tiến trình mới để cấu hình OpenSSL có hiệu lực trước khi nạp thư viện.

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
Vector chuẩn mới kiểm tra ChaCha20-Poly1305 (RFC 8439), chưa có cho AES-GCM.
