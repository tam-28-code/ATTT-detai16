# Đề tài 16: So sánh AES-GCM và ChaCha20-Poly1305

Đồ án môn An toàn thông tin. GV: TS. Lê Quốc Tuấn.

## Thành viên
Võ Hữu Duy | Hiệu năng |
Đinh Lâm Hoàng Tâm | Toàn vẹn |
Bùi Minh Khôi | Nonce và phân tích |

## Môi trường
- Windows, Python 3.14.3, pytest 9.2.0
- cryptography: 46.0.7

## Cài đặt
```
py -m pip install -r requirements.txt
```

## Chạy kiểm thử
```
py -m pytest -v
```
Kết quả hiện tại: 9 ca đạt, log ở `results/test_log.txt`.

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