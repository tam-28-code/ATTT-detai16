# Nhận xét số liệu — phần hiệu năng của Võ Hữu Duy

Dữ liệu cùng lần chạy với `metadata.json`, ba lượt độc lập/chế độ, 21 batch/ca.
Bảng đầy đủ ở [summary.md](summary.md), dữ liệu gốc ở [raw.csv](raw.csv).

## Mã hóa — trích số liệu 1 MB và 100 MB

| Bản rõ | Chế độ | Thuật toán | MB/s | Độ trễ (µs) | CV (%) |
|---|---|---|---:|---:|---:|
| 1 MB | auto | AES-256-GCM | 2909.64 | 343.685 | 32.8 |
| 1 MB | auto | ChaCha20-Poly1305 | 1344.87 | 743.567 | 58.1 |
| 1 MB | aes_hw_disabled | AES-256-GCM | 190.31 | 5254.500 | 32.4 |
| 1 MB | aes_hw_disabled | ChaCha20-Poly1305 | 1024.87 | 975.731 | 51.4 |
| 100 MB | auto | AES-256-GCM | 1377.98 | 72569.800 | 18.4 |
| 100 MB | auto | ChaCha20-Poly1305 | 568.01 | 176052.500 | 31.3 |
| 100 MB | aes_hw_disabled | AES-256-GCM | 164.42 | 608210.600 | 12.4 |
| 100 MB | aes_hw_disabled | ChaCha20-Poly1305 | 926.48 | 107935.600 | 11.5 |

## Giải mã và xác thực — trích số liệu 1 MB và 100 MB

| Bản rõ | Chế độ | Thuật toán | MB/s | Độ trễ (µs) | CV (%) |
|---|---|---|---:|---:|---:|
| 1 MB | auto | AES-256-GCM | 2974.70 | 336.169 | 26.8 |
| 1 MB | auto | ChaCha20-Poly1305 | 1390.99 | 718.914 | 64.0 |
| 1 MB | aes_hw_disabled | AES-256-GCM | 183.19 | 5458.680 | 29.5 |
| 1 MB | aes_hw_disabled | ChaCha20-Poly1305 | 911.82 | 1096.708 | 45.5 |
| 100 MB | auto | AES-256-GCM | 1270.49 | 78710.000 | 18.1 |
| 100 MB | auto | ChaCha20-Poly1305 | 460.17 | 217313.100 | 21.3 |
| 100 MB | aes_hw_disabled | AES-256-GCM | 142.68 | 700880.700 | 11.1 |
| 100 MB | aes_hw_disabled | ChaCha20-Poly1305 | 824.55 | 121278.300 | 11.3 |

Tại 100 MB, tỷ số thông lượng AES-256-GCM `auto` / `aes_hw_disabled` là
8.38 khi mã hóa và 8.90 khi giải mã. Trong lần đo này,
AES-GCM `auto` nhanh hơn ChaCha20-Poly1305 tại 1 MB và 100 MB; khi che tăng tốc
AES/GHASH, thứ hạng đổi chiều tại các điểm đó.

CV toàn bảng dao động 10.2–75.0%, với 69/80 ca có CV trên 20%.
ChaCha20-Poly1305 cũng biến động giữa hai chế độ. Chưa tách riêng ảnh hưởng
của tải nền, xung CPU, scheduler và thứ tự chạy khỏi các yếu tố triển khai.
Không quy mọi chênh lệch cho mặt nạ, không xem các tỷ số là hằng số của thuật
toán, và không khẳng định các chênh lệch nhỏ có ý nghĩa thống kê. Chưa tính
khoảng tin cậy. Kết quả mô tả lần đo trên một máy; cần phiên đo được kiểm soát
chặt hơn nếu dùng cho công bố đòi hỏi độ chính xác cao.

Đơn vị thập phân; độ trễ là trung vị các trung bình batch. Thông lượng dùng số
byte bản rõ. Đây là phép đo API AEAD trong RAM, gồm cấp phát đầu ra, không gồm
định dạng gói, tạo khóa/nonce hoặc I/O. Cấu hình thực đo được lưu trong
[`metadata.json`](metadata.json); hướng dẫn chạy lại có trong [README](../../README.md).
