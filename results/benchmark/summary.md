# Kết quả đo hiệu năng AEAD

Bắt đầu (UTC): 2026-12-25T07:23:39.791362+00:00

Đơn vị thập phân: 1 KB = 1.000 B; 1 MB = 1.000.000 B.
Thông lượng = kích thước bản rõ / trung vị thời gian mỗi thao tác.
Độ trễ là trung vị của thời gian trung bình mỗi thao tác trong batch.
P95 trong CSV là phân vị các trung bình batch, không phải P95 độ trễ từng yêu cầu.

`auto`: OpenSSL tự chọn tối ưu theo CPU; `aes_hw_disabled`: che AES-NI/PCLMULQDQ/VAES/VPCLMULQDQ.
Không đo trực tiếp lệnh CPU đã thực thi. SIMD khác vẫn được giữ nguyên.

## Mã hóa

| Chế độ | Thuật toán | Bản rõ (B) | MB/s | Độ trễ (µs) | CV (%) |
|---|---|---:|---:|---:|---:|
| aes_hw_disabled | AES-256-GCM | 1000 | 120.08 | 8.328 | 40.4 |
| aes_hw_disabled | AES-256-GCM | 4000 | 158.07 | 25.305 | 38.4 |
| aes_hw_disabled | AES-256-GCM | 16000 | 175.75 | 91.038 | 34.3 |
| aes_hw_disabled | AES-256-GCM | 64000 | 151.90 | 421.322 | 36.7 |
| aes_hw_disabled | AES-256-GCM | 256000 | 205.07 | 1248.376 | 37.4 |
| aes_hw_disabled | AES-256-GCM | 1000000 | 190.31 | 5254.500 | 32.4 |
| aes_hw_disabled | AES-256-GCM | 4000000 | 176.34 | 22683.500 | 20.9 |
| aes_hw_disabled | AES-256-GCM | 16000000 | 148.70 | 107601.700 | 20.6 |
| aes_hw_disabled | AES-256-GCM | 64000000 | 170.41 | 375554.500 | 19.1 |
| aes_hw_disabled | AES-256-GCM | 100000000 | 164.42 | 608210.600 | 12.4 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000 | 377.21 | 2.651 | 58.6 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000 | 801.98 | 4.988 | 62.9 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000 | 1338.82 | 11.951 | 70.8 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000 | 758.90 | 84.333 | 75.0 |
| aes_hw_disabled | ChaCha20-Poly1305 | 256000 | 1686.87 | 151.760 | 72.8 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000000 | 1024.87 | 975.731 | 51.4 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000000 | 1146.62 | 3488.520 | 55.3 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000000 | 696.90 | 22958.750 | 44.2 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000000 | 1049.62 | 60974.400 | 30.9 |
| aes_hw_disabled | ChaCha20-Poly1305 | 100000000 | 926.48 | 107935.600 | 11.5 |
| auto | AES-256-GCM | 1000 | 451.22 | 2.216 | 34.8 |
| auto | AES-256-GCM | 4000 | 1240.80 | 3.224 | 34.2 |
| auto | AES-256-GCM | 16000 | 2686.08 | 5.957 | 39.5 |
| auto | AES-256-GCM | 64000 | 3020.59 | 21.188 | 29.0 |
| auto | AES-256-GCM | 256000 | 2914.55 | 87.835 | 21.7 |
| auto | AES-256-GCM | 1000000 | 2909.64 | 343.685 | 32.8 |
| auto | AES-256-GCM | 4000000 | 1751.73 | 2283.457 | 22.6 |
| auto | AES-256-GCM | 16000000 | 1401.61 | 11415.467 | 20.4 |
| auto | AES-256-GCM | 64000000 | 1461.23 | 43798.800 | 17.5 |
| auto | AES-256-GCM | 100000000 | 1377.98 | 72569.800 | 18.4 |
| auto | ChaCha20-Poly1305 | 1000 | 335.50 | 2.981 | 41.7 |
| auto | ChaCha20-Poly1305 | 4000 | 795.34 | 5.029 | 52.7 |
| auto | ChaCha20-Poly1305 | 16000 | 1213.10 | 13.189 | 53.4 |
| auto | ChaCha20-Poly1305 | 64000 | 754.84 | 84.786 | 42.7 |
| auto | ChaCha20-Poly1305 | 256000 | 1170.59 | 218.693 | 56.9 |
| auto | ChaCha20-Poly1305 | 1000000 | 1344.87 | 743.567 | 58.1 |
| auto | ChaCha20-Poly1305 | 4000000 | 894.33 | 4472.614 | 47.7 |
| auto | ChaCha20-Poly1305 | 16000000 | 895.65 | 17864.050 | 43.0 |
| auto | ChaCha20-Poly1305 | 64000000 | 460.26 | 139053.200 | 34.3 |
| auto | ChaCha20-Poly1305 | 100000000 | 568.01 | 176052.500 | 31.3 |

## Giải mã và xác thực

| Chế độ | Thuật toán | Bản rõ (B) | MB/s | Độ trễ (µs) | CV (%) |
|---|---|---:|---:|---:|---:|
| aes_hw_disabled | AES-256-GCM | 1000 | 132.03 | 7.574 | 43.2 |
| aes_hw_disabled | AES-256-GCM | 4000 | 153.19 | 26.111 | 39.6 |
| aes_hw_disabled | AES-256-GCM | 16000 | 149.39 | 107.101 | 38.6 |
| aes_hw_disabled | AES-256-GCM | 64000 | 167.44 | 382.228 | 44.1 |
| aes_hw_disabled | AES-256-GCM | 256000 | 201.92 | 1267.844 | 36.3 |
| aes_hw_disabled | AES-256-GCM | 1000000 | 183.19 | 5458.680 | 29.5 |
| aes_hw_disabled | AES-256-GCM | 4000000 | 139.93 | 28585.000 | 23.8 |
| aes_hw_disabled | AES-256-GCM | 16000000 | 152.82 | 104698.400 | 25.8 |
| aes_hw_disabled | AES-256-GCM | 64000000 | 141.19 | 453305.000 | 10.2 |
| aes_hw_disabled | AES-256-GCM | 100000000 | 142.68 | 700880.700 | 11.1 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000 | 347.22 | 2.880 | 56.3 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000 | 853.14 | 4.689 | 73.3 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000 | 1217.01 | 13.147 | 63.9 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000 | 618.78 | 103.429 | 57.2 |
| aes_hw_disabled | ChaCha20-Poly1305 | 256000 | 1660.13 | 154.205 | 67.6 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000000 | 911.82 | 1096.708 | 45.5 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000000 | 932.39 | 4290.033 | 41.5 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000000 | 730.46 | 21904.050 | 43.4 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000000 | 1048.45 | 61042.400 | 20.8 |
| aes_hw_disabled | ChaCha20-Poly1305 | 100000000 | 824.55 | 121278.300 | 11.3 |
| auto | AES-256-GCM | 1000 | 370.33 | 2.700 | 28.3 |
| auto | AES-256-GCM | 4000 | 1686.79 | 2.371 | 50.1 |
| auto | AES-256-GCM | 16000 | 1853.63 | 8.632 | 31.1 |
| auto | AES-256-GCM | 64000 | 2965.71 | 21.580 | 27.6 |
| auto | AES-256-GCM | 256000 | 2967.47 | 86.269 | 38.0 |
| auto | AES-256-GCM | 1000000 | 2974.70 | 336.169 | 26.8 |
| auto | AES-256-GCM | 4000000 | 2059.59 | 1942.131 | 19.6 |
| auto | AES-256-GCM | 16000000 | 1464.98 | 10921.667 | 19.1 |
| auto | AES-256-GCM | 64000000 | 1606.27 | 39843.800 | 20.7 |
| auto | AES-256-GCM | 100000000 | 1270.49 | 78710.000 | 18.1 |
| auto | ChaCha20-Poly1305 | 1000 | 372.60 | 2.684 | 43.2 |
| auto | ChaCha20-Poly1305 | 4000 | 751.18 | 5.325 | 48.0 |
| auto | ChaCha20-Poly1305 | 16000 | 803.49 | 19.913 | 46.3 |
| auto | ChaCha20-Poly1305 | 64000 | 1436.27 | 44.560 | 55.1 |
| auto | ChaCha20-Poly1305 | 256000 | 1301.94 | 196.629 | 51.9 |
| auto | ChaCha20-Poly1305 | 1000000 | 1390.99 | 718.914 | 64.0 |
| auto | ChaCha20-Poly1305 | 4000000 | 842.64 | 4747.000 | 35.0 |
| auto | ChaCha20-Poly1305 | 16000000 | 1008.45 | 15865.900 | 44.7 |
| auto | ChaCha20-Poly1305 | 64000000 | 521.83 | 122644.400 | 37.6 |
| auto | ChaCha20-Poly1305 | 100000000 | 460.17 | 217313.100 | 21.3 |
