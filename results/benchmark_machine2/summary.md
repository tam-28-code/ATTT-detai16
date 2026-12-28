# Kết quả đo hiệu năng AEAD

Bắt đầu (UTC): 2026-12-28T19:06:09.034287+00:00

Đơn vị thập phân: 1 KB = 1.000 B; 1 MB = 1.000.000 B.
Thông lượng = kích thước bản rõ / trung vị thời gian mỗi thao tác.
Độ trễ là trung vị của thời gian trung bình mỗi thao tác trong batch.
P95 trong CSV là phân vị các trung bình batch, không phải P95 độ trễ từng yêu cầu.

`auto`: OpenSSL tự chọn tối ưu theo CPU; `aes_hw_disabled`: che AES-NI/PCLMULQDQ/VAES/VPCLMULQDQ.
Không đo trực tiếp lệnh CPU đã thực thi. SIMD khác vẫn được giữ nguyên.

## Mã hóa

| Chế độ | Thuật toán | Bản rõ (B) | MB/s | Độ trễ (µs) | CV (%) |
|---|---|---:|---:|---:|---:|
| aes_hw_disabled | AES-256-GCM | 1000 | 212.98 | 4.695 | 20.6 |
| aes_hw_disabled | AES-256-GCM | 4000 | 248.16 | 16.119 | 20.7 |
| aes_hw_disabled | AES-256-GCM | 16000 | 258.01 | 62.012 | 20.5 |
| aes_hw_disabled | AES-256-GCM | 64000 | 265.54 | 241.022 | 12.8 |
| aes_hw_disabled | AES-256-GCM | 256000 | 267.88 | 955.667 | 12.7 |
| aes_hw_disabled | AES-256-GCM | 1000000 | 245.66 | 4070.683 | 11.4 |
| aes_hw_disabled | AES-256-GCM | 4000000 | 229.10 | 17459.600 | 9.0 |
| aes_hw_disabled | AES-256-GCM | 16000000 | 244.24 | 65508.500 | 10.3 |
| aes_hw_disabled | AES-256-GCM | 64000000 | 244.37 | 261898.300 | 10.6 |
| aes_hw_disabled | AES-256-GCM | 100000000 | 235.80 | 424081.200 | 11.2 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000 | 838.21 | 1.193 | 35.9 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000 | 1471.73 | 2.718 | 41.7 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000 | 2050.69 | 7.802 | 33.0 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000 | 2178.54 | 29.378 | 39.7 |
| aes_hw_disabled | ChaCha20-Poly1305 | 256000 | 2243.62 | 114.101 | 32.1 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000000 | 1212.98 | 824.413 | 43.5 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000000 | 1002.23 | 3991.083 | 24.4 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000000 | 1140.17 | 14032.950 | 19.5 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000000 | 1178.84 | 54290.500 | 25.8 |
| aes_hw_disabled | ChaCha20-Poly1305 | 100000000 | 825.50 | 121138.600 | 24.5 |
| auto | AES-256-GCM | 1000 | 1504.33 | 0.665 | 15.2 |
| auto | AES-256-GCM | 4000 | 2993.55 | 1.336 | 37.6 |
| auto | AES-256-GCM | 16000 | 2988.55 | 5.354 | 30.8 |
| auto | AES-256-GCM | 64000 | 5113.91 | 12.515 | 23.5 |
| auto | AES-256-GCM | 256000 | 4974.62 | 51.461 | 21.4 |
| auto | AES-256-GCM | 1000000 | 3158.29 | 316.627 | 44.8 |
| auto | AES-256-GCM | 4000000 | 1761.58 | 2270.689 | 20.9 |
| auto | AES-256-GCM | 16000000 | 1742.38 | 9182.867 | 12.1 |
| auto | AES-256-GCM | 64000000 | 1971.68 | 32459.600 | 13.2 |
| auto | AES-256-GCM | 100000000 | 1807.43 | 55327.300 | 20.1 |
| auto | ChaCha20-Poly1305 | 1000 | 874.78 | 1.143 | 10.9 |
| auto | ChaCha20-Poly1305 | 4000 | 1407.15 | 2.843 | 36.6 |
| auto | ChaCha20-Poly1305 | 16000 | 1826.48 | 8.760 | 38.7 |
| auto | ChaCha20-Poly1305 | 64000 | 2008.30 | 31.868 | 33.2 |
| auto | ChaCha20-Poly1305 | 256000 | 2099.32 | 121.944 | 50.8 |
| auto | ChaCha20-Poly1305 | 1000000 | 1716.90 | 582.444 | 51.7 |
| auto | ChaCha20-Poly1305 | 4000000 | 1104.11 | 3622.833 | 22.6 |
| auto | ChaCha20-Poly1305 | 16000000 | 1163.07 | 13756.750 | 18.9 |
| auto | ChaCha20-Poly1305 | 64000000 | 1094.57 | 58470.400 | 21.2 |
| auto | ChaCha20-Poly1305 | 100000000 | 1245.16 | 80310.700 | 19.8 |

## Giải mã và xác thực

| Chế độ | Thuật toán | Bản rõ (B) | MB/s | Độ trễ (µs) | CV (%) |
|---|---|---:|---:|---:|---:|
| aes_hw_disabled | AES-256-GCM | 1000 | 218.67 | 4.573 | 25.8 |
| aes_hw_disabled | AES-256-GCM | 4000 | 245.23 | 16.311 | 12.9 |
| aes_hw_disabled | AES-256-GCM | 16000 | 260.75 | 61.362 | 19.5 |
| aes_hw_disabled | AES-256-GCM | 64000 | 262.34 | 243.954 | 15.1 |
| aes_hw_disabled | AES-256-GCM | 256000 | 256.46 | 998.200 | 11.6 |
| aes_hw_disabled | AES-256-GCM | 1000000 | 246.58 | 4055.450 | 18.1 |
| aes_hw_disabled | AES-256-GCM | 4000000 | 246.40 | 16233.950 | 15.2 |
| aes_hw_disabled | AES-256-GCM | 16000000 | 251.09 | 63721.100 | 9.6 |
| aes_hw_disabled | AES-256-GCM | 64000000 | 256.52 | 249496.100 | 15.2 |
| aes_hw_disabled | AES-256-GCM | 100000000 | 216.21 | 462520.000 | 10.0 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000 | 883.75 | 1.132 | 35.7 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000 | 1571.46 | 2.545 | 47.5 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000 | 1972.52 | 8.111 | 50.3 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000 | 2146.61 | 29.814 | 28.6 |
| aes_hw_disabled | ChaCha20-Poly1305 | 256000 | 2244.17 | 114.073 | 36.1 |
| aes_hw_disabled | ChaCha20-Poly1305 | 1000000 | 1208.68 | 827.347 | 36.4 |
| aes_hw_disabled | ChaCha20-Poly1305 | 4000000 | 1057.99 | 3780.750 | 19.8 |
| aes_hw_disabled | ChaCha20-Poly1305 | 16000000 | 1208.96 | 13234.500 | 30.5 |
| aes_hw_disabled | ChaCha20-Poly1305 | 64000000 | 1252.41 | 51101.500 | 27.3 |
| aes_hw_disabled | ChaCha20-Poly1305 | 100000000 | 884.36 | 113076.100 | 22.4 |
| auto | AES-256-GCM | 1000 | 1499.38 | 0.667 | 29.9 |
| auto | AES-256-GCM | 4000 | 2910.12 | 1.375 | 28.2 |
| auto | AES-256-GCM | 16000 | 4053.99 | 3.947 | 20.9 |
| auto | AES-256-GCM | 64000 | 5119.18 | 12.502 | 23.8 |
| auto | AES-256-GCM | 256000 | 5384.62 | 47.543 | 22.1 |
| auto | AES-256-GCM | 1000000 | 4518.23 | 221.326 | 22.6 |
| auto | AES-256-GCM | 4000000 | 1683.47 | 2376.045 | 12.5 |
| auto | AES-256-GCM | 16000000 | 1820.92 | 8786.767 | 10.7 |
| auto | AES-256-GCM | 64000000 | 1967.29 | 32532.100 | 9.9 |
| auto | AES-256-GCM | 100000000 | 1966.22 | 50859.100 | 7.3 |
| auto | ChaCha20-Poly1305 | 1000 | 909.25 | 1.100 | 9.3 |
| auto | ChaCha20-Poly1305 | 4000 | 1313.45 | 3.045 | 57.5 |
| auto | ChaCha20-Poly1305 | 16000 | 1909.48 | 8.379 | 49.0 |
| auto | ChaCha20-Poly1305 | 64000 | 2081.93 | 30.741 | 39.5 |
| auto | ChaCha20-Poly1305 | 256000 | 1973.74 | 129.703 | 48.7 |
| auto | ChaCha20-Poly1305 | 1000000 | 1817.57 | 550.184 | 33.7 |
| auto | ChaCha20-Poly1305 | 4000000 | 1146.71 | 3488.229 | 25.8 |
| auto | ChaCha20-Poly1305 | 16000000 | 1158.55 | 13810.350 | 22.7 |
| auto | ChaCha20-Poly1305 | 64000000 | 1161.87 | 55083.400 | 25.4 |
| auto | ChaCha20-Poly1305 | 100000000 | 1231.72 | 81187.000 | 16.7 |
