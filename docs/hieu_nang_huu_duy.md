# Phần hiệu năng — Võ Hữu Duy

## 1. Phạm vi phụ trách

Theo bảng phân công: trình bày cấu trúc AES-GCM, tăng tốc phần cứng, thông lượng
và độ trễ; xây dựng `src/benchmark.py`; đo từ 1 KB đến 100 MB khi cho phép/che
tăng tốc AES-GCM; cung cấp phương pháp đo và bảng kết quả cho báo cáo nhóm.

Đối tượng so sánh là AES-256-GCM và ChaCha20-Poly1305 trong cùng thư viện
`cryptography`, cùng máy, cùng kích thước bản rõ và AAD. Đây là phép đo tốc độ
triển khai API AEAD, không phải đánh giá độ an toàn mật mã. Mã đóng gói của
Tâm và phần nonce/phân tích của Khôi được giữ nguyên.

## 2. Cấu trúc AES-GCM

AES là mã khối có kích thước khối 128 bit. Trong phép đo này sử dụng khóa 256 bit
để thống nhất độ dài khóa với ChaCha20-Poly1305 và với `packet.py`.
GCM kết hợp mã hóa theo bộ đếm (CTR) với xác thực GHASH: các khối bộ đếm được
mã hóa bằng AES để tạo dòng khóa cho bản rõ; GHASH xử lý AAD, bản mã và độ dài
để tạo phần xác thực. Thẻ còn kết hợp một giá trị được mã hóa bằng AES.
AAD được xác thực nhưng không mã hóa. Khi giải mã, API kiểm tra thẻ trước khi
trả kết quả thành công. Cấu trúc chế độ được quy định trong
[NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final).

Bộ đo dùng nonce 96 bit và thẻ 128 bit cho cả hai thuật toán. API trả về
`ciphertext || tag`, nên đầu ra dài hơn bản rõ 16 byte. Giải mã bao gồm xác
thực thẻ. Các tham số và hành vi API tham khảo
[tài liệu AEAD của cryptography](https://cryptography.io/en/latest/hazmat/primitives/aead/).

## 3. Tăng tốc phần cứng

Trên x86/x64, AES-NI và VAES tăng tốc các phép AES; PCLMULQDQ và VPCLMULQDQ
hỗ trợ phép nhân không nhớ dùng trong GHASH. OpenSSL tự phát hiện khả năng CPU
khi khởi tạo và chọn đường thực thi tương ứng.

Hai chế độ của benchmark:

| Chế độ | Cấu hình tiến trình con | Cách diễn giải |
|---|---|---|
| `auto` | Gỡ `OPENSSL_ia32cap` kế thừa | Cho OpenSSL tự phát hiện và dùng tăng tốc sẵn có |
| `aes_hw_disabled` | Đặt mặt nạ bên dưới trước khi import `cryptography` | Che bốn khả năng AES/GHASH đã nêu khỏi bộ chọn tối ưu của OpenSSL |

```text
OPENSSL_ia32cap=~0x200000200000000:~0x60000000000:~0x0:~0x0:~0x0
```

Mặt nạ thứ nhất xóa bit 57 và 33 của vector 64 bit đầu; mặt nạ thứ hai xóa bit
41 và 42 của vector tiếp theo. Ba vector bổ sung được giữ nguyên theo cú pháp
OpenSSL mới. Mỗi chế độ dùng interpreter riêng vì đặt biến sau khi OpenSSL đã
khởi tạo có thể không đổi đường thực thi. Cấu hình chỉ nằm trong môi trường
tiến trình con, không sửa biến môi trường toàn máy.
Tham khảo [OpenSSL OPENSSL_ia32cap](https://docs.openssl.org/4.0/man3/OPENSSL_ia32cap/).

Đây không phải phép tắt mọi tăng tốc CPU: các tối ưu SIMD khác vẫn được phép.
Chế độ `auto` cũng không chứng minh một tập lệnh cụ thể đã thực thi; chương trình
không thu dấu vết lệnh máy. Trên ARM, chỉ dùng `--modes auto`; mặt nạ x86 không
được báo cáo là phép tắt tăng tốc ARM.

## 4. Thông lượng và độ trễ

Với kích thước bản rõ `S` byte, một batch thực hiện `n` thao tác trong `T` ns:

```text
thời gian mỗi thao tác = T / n (ns)
độ trễ báo cáo = median(T / n) / 1.000 (µs)
thông lượng = S × 1.000 / median(T / n) (MB/s)
```

Thông lượng dùng số byte bản rõ, không cộng AAD, nonce hoặc thẻ. MB/s càng lớn
thì lượng dữ liệu xử lý mỗi giây càng cao; độ trễ càng thấp thì mỗi thao tác
hoàn tất càng nhanh. Đây là độ trễ trung bình trong batch, sau đó lấy trung vị
giữa các batch, không phải phép đo thời gian đáp ứng ứng dụng mạng.

`summary.csv` còn có min, mean, độ lệch chuẩn mẫu, CV và P95 các trung bình batch.
CV = độ lệch chuẩn / trung bình × 100%; CV cao gợi ý biến động thời gian đo.
P95 này không được gọi là P95 từng yêu cầu độc lập.

## 5. Quy trình thực nghiệm

1. Dùng 10 kích thước: 1, 4, 16, 64, 256 KB; 1, 4, 16, 64, 100 MB.
   Quy ước 1 KB = 1.000 B và 1 MB = 1.000.000 B, ghi số byte trong mọi dòng CSV.
2. Mỗi chế độ chạy 3 lượt tiến trình mới; đảo thứ tự chế độ và thuật toán giữa
   các lượt nhằm giảm thiên lệch do thứ tự chạy. Các phép đo chạy tuần tự.
3. Mỗi ca là một tổ hợp chế độ × thuật toán × chiều xử lý × kích thước.
   Tạo khóa ngẫu nhiên 32 byte riêng cho từng ca; dữ liệu tổng hợp là byte `A5`
   lặp lại, không dùng tài liệu người dùng. AAD cố định được ghi độ dài trong metadata.
4. Kiểm tra giải mã khớp bản rõ trước khi đo, làm nóng 2 lần, đo hiệu chỉnh một
   lần để chọn số thao tác mỗi batch. Mục tiêu là 20 ms/batch, tối đa 4.096 thao
   tác hoặc 128 MB dữ liệu/batch; tối thiểu một thao tác. Mục tiêu thời gian
   không được bảo đảm khi chạm giới hạn. Không giữ đồng thời một batch bản mã lớn.
5. Đo 7 batch bằng `perf_counter_ns`; tạm tắt garbage collector chu kỳ trong ca
   và khôi phục trạng thái sau đó. Việc cấp phát/giải phóng đầu ra trong API và
   chi phí vòng lặp Python vẫn nằm trong khoảng đo.
6. Nonce mã hóa là bộ đếm 12 byte tăng dần, không lặp trong một khóa, bao gồm
   setup, làm nóng, hiệu chỉnh và lấy mẫu. Danh sách nonce được tạo ngoài khoảng
   đo. Giải mã lặp lại một bản mã hợp lệ đã chuẩn bị trước; không có mã hóa lại
   với cặp khóa/nonce cũ.
7. Kiểm tra đầu ra cuối mỗi batch ngoài khoảng đo. Lưu số thao tác và tổng ns
   từng batch vào `raw.csv`; gộp 21 batch/ca để tính các thống kê.

Cấu hình mặc định tạo **80 ca tổng hợp**, **1.680 dòng batch**, **6 tiến trình đo**.
Không tính vào thời gian: tạo khóa/đối tượng AEAD, tạo bản rõ/nonce, kiểm tra đầu
ra, khởi động interpreter, ghi file, vẽ biểu đồ và định dạng/đọc gói `packet.py`.
Vì vậy số liệu không đại diện cho thông lượng truyền file hoặc toàn bộ giao thức.

## 6. Chạy lại và đọc kết quả

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/benchmark.py --plot
.\.venv\Scripts\python.exe -m pytest -v
```

Dùng `--output results/benchmark_lan2` nếu muốn giữ nguyên lần đo được đính kèm.
Thư viện trực tiếp của lần đo được ghi ở
[`requirements-measured.txt`](../results/benchmark/requirements-measured.txt);
có thể truyền file này cho `pip install -r` trong môi trường Python tương thích.

| Tệp | Ý nghĩa |
|---|---|
| [`metadata.json`](../results/benchmark/metadata.json) | Thời điểm UTC, lệnh chạy, cấu hình và CPU/Python/cryptography/OpenSSL từng tiến trình |
| [`raw.csv`](../results/benchmark/raw.csv) | Dữ liệu từng batch để kiểm tra và tính lại |
| [`summary.csv`](../results/benchmark/summary.csv) | Thống kê của 80 ca, giữ độ chính xác dạng số |
| [`summary.md`](../results/benchmark/summary.md) | Bảng thông lượng và độ trễ đầy đủ để đưa vào báo cáo |
| [`analysis.md`](../results/benchmark/analysis.md) | Trích số liệu, nhận xét và độ biến động thực tế của lần đo |
| [`performance.png`](../results/benchmark/performance.png) | Đồ thị thông lượng và độ trễ, tách mã hóa/giải mã |
| [`test_log.txt`](../results/benchmark/test_log.txt) | Kiểm thử chức năng và bộ đo sau khi bổ sung |

![Thông lượng và độ trễ](../results/benchmark/performance.png)

## 7. Giới hạn diễn giải

Kết quả gắn với một máy và các phiên bản thư viện đã ghi. Không cố định xung CPU,
nguồn điện, nhiệt độ hoặc CPU affinity; scheduler và tiến trình nền có thể làm
biến động. Chưa dùng bộ đếm phần cứng để xác nhận từng tập lệnh thực thi. Không
dùng số liệu này để suy ra tốc độ trên mọi CPU hoặc trên máy thứ hai.

Đối với bản rõ nhỏ, chi phí gọi API/vòng lặp có thể chiếm tỷ lệ đáng kể; đối với
bản rõ lớn, cấp phát và băng thông bộ nhớ cũng ảnh hưởng. Kết quả là triển khai
trong môi trường Python/OpenSSL này, không phải tốc độ thuần của AES hay GHASH.
Phần mô phỏng nonce, kiểm thử tính toàn vẹn mở rộng, đo máy thứ hai và kết luận
chung của nhóm thuộc các hạng mục phân công khác.

Trong lần đo đính kèm, 69/80 ca có CV trên 20% (toàn bảng khoảng 10,2–75,0%).
ChaCha20-Poly1305 cũng biến động giữa hai chế độ. Vì vậy chỉ dùng các trung vị
để mô tả lần chạy; không quy mọi chênh lệch cho mặt nạ tăng tốc, không kết luận
ý nghĩa thống kê cho chênh lệch nhỏ. Nhận xét và số liệu tiêu biểu được ghi tại
[`analysis.md`](../results/benchmark/analysis.md).
