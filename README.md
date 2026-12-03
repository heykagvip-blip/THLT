# Chủ đề 2: Xây dựng NFA-ε và Kiểm tra chuỗi thuộc NFA-ε

Dự án hỗ trợ **hai phiên bản** chạy độc lập, không cần cài đặt thêm thư viện ngoài:
1. **Phiên bản Python + Tkinter GUI** ([gui.py](gui.py) + [nfa_engine.py](nfa_engine.py)) — giao diện desktop Python thuần chuẩn thư viện `tkinter`.
2. **Phiên bản Web** ([index.html](index.html) + [nfa.js](nfa.js) + [app.js](app.js) + [style.css](style.css)) — mở trực tiếp trên trình duyệt.

## Tính năng chính

1. **Ba cách xây dựng NFA-ε**:
   - **Từ Biểu thức chính quy (Regex → NFA-ε)** bằng thuật toán **Thompson** (hỗ trợ nối, hợp `+` hoặc `|`, sao Kleene `*`, tuỳ chọn `?`, ngoặc `(...)`, và `ε`).
   - **Nhập thủ công 5-bộ** $M = (Q, \Sigma, \delta, q_0, F)$ với bảng hàm chuyển $\delta$ hỗ trợ chuyển dịch `ε`.
   - **Nạp file `.txt`** theo đúng quy ước `nfa.txt` trong báo cáo THLT 22 (có sẵn các tệp mẫu [nfa.txt](nfa.txt), [nfa_012_mau.txt](nfa_012_mau.txt), [nfa_hinh14_mau.txt](nfa_hinh14_mau.txt)).

2. **Trực quan hoá đồ thị trạng thái**:
   - Tự động bố trí theo tầng DAG + barycenter, uốn cong cung lặp tránh chồng đường, hỗ trợ kéo thả đỉnh và phóng to/thu nhỏ.
   - Đánh dấu trực tiếp các trạng thái đang hoạt động và các cạnh vừa đi qua ở từng bước mô phỏng.

3. **Kiểm tra chuỗi & Mô phỏng từng bước**:
   - Hiển thị bảng hàm chuyển $\delta$ và bảng $\varepsilon\text{-closure}(q)$ cho mọi trạng thái.
   - Theo dõi từng bước đọc ký tự và **Kiểm tra hàng loạt (Batch Test)** nhiều chuỗi cùng lúc.

## Cách chạy

### 1. Chạy bản Python GUI (Tkinter)
```bash
python3 gui.py
```

Chạy kiểm thử tự động cho Python:
```bash
python3 -m unittest test_nfa_engine.py -v
```

### 2. Chạy bản Web
Mở trực tiếp [index.html](index.html) bằng trình duyệt hoặc chạy server cục bộ:
```bash
python3 -m http.server 8080
```
Chạy kiểm thử tự động cho JavaScript:
```bash
node --test nfa.test.js
```
