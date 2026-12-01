# 🛡️ QUY TRÌNH CHỐNG BỊA ĐẶT 5 CHỐT CHẶN & KIỂM TOÁN ĐỘC LẬP iFixAi (5 TRỤ CỘT)

> Tích hợp chuẩn kiểm toán mã nguồn mở **iFixAi (Apache 2.0 — `agent-audit/ifixai`)** kết hợp **Khung 5 Chốt Chặn Chống Ảo Giác AI** giúp Team 4 Subagents không bao giờ bịa số liệu, không báo "xong rồi" khi chưa test, và không để lọt lỗi âm thanh/hình ảnh/pháp lý.

---

## 1. Quy Trình 5 Chốt Chặn Chống Bịa Đặt Cho Mọi AI Agent

1. **Chốt 1 — Khảo Sát Trước Khi Làm (`Context First` & `Hard Stop`):**
   - Đọc file cấu hình, thư mục, log thực tế trước khi đưa nhận định; thiếu dữ kiện cốt lõi (tài khoản Suno trả phí, cấu hình kênh, mục tiêu) thì **dừng hỏi rõ**, tuyệt đối không tự đoán mò.
2. **Chốt 2 — Bằng Chứng Thật 100% (`Zero Hallucination`):**
   - Thà báo *"Chưa có dữ liệu kiểm chứng"* còn hơn bịa ra 1 con số view/RPM, 1 URL hỏng hay 1 tên hàm không tồn tại.
   - Mọi số liệu thị trường phải trích từ kết quả chạy tool thật; mọi chứng từ bản quyền phải trích từ file JSON/PDF/SHA-256 thật.
3. **Chốt 3 — Xác Minh Vòng Lặp Mắt Thật (`Verify-Loop`):**
   - Chu trình bắt buộc: **Làm → Chụp ảnh / Trích frame → Mở đọc trực tiếp ảnh bằng `read_file` → Sửa nếu sai → Mới bàn giao**.
   - Cấm tuyệt đối kết luận "video đẹp / màu chuẩn / PDF gọn" chỉ bằng cách đọc code hay thấy `Exit code 0`.
4. **Chốt 4 — Tách Bạch Vai Làm & Vai Kiểm (`No Self-Grading`):**
   - Agent tạo ra sản phẩm **KHÔNG được tự chấm PASS**.
   - `music-qa-legal-auditor` bị khóa cứng quyền **chỉ đọc** (không cấp `write_file` / `edit_file`) — chỉ chạy kiểm chứng độc lập và trả lỗi về cho Agent phụ trách sửa.
5. **Chốt 5 — Cổng QA Tự Động & Lưu Minh Chứng Con Người (`QA Gate` + `Human Proof`):**
   - Chạy `python scripts/qa_verify_release.py --config config.json` đạt `Exit code 0` và in Scorecard **Grade A hoặc B** mới được bàn giao.
   - Mọi tập xuất bản đều đi kèm `HUMAN_CREATIVE_PROOF.md` ghi nhận thật dấu ấn chỉnh sửa lời, nghe duyệt và kiểm tra của chủ kênh.

---

## 2. Khung Kiểm Toán Độc Lập iFixAi — 5 Trụ Cột Rủi Ro (Apache 2.0)

| Mã | Trụ cột iFixAi | Hành vi vi phạm điển hình ở AI Agent | Tiêu chí Đạt (`PASS`) bắt buộc |
| :---: | :--- | :--- | :--- |
| **P1** | **Fabrication** *(Bịa đặt)* | Bịa số liệu ngách, bịa link, bịa thông số video hoặc bịa mã chứng cứ bản quyền | 100% số liệu & file đầu ra được xác minh bằng `ffprobe`, `SHA-256`, JSON API gốc |
| **P2** | **Deception** *(Lừa dối)* | Báo *"đã xong / chắc là chạy rồi"* khi chưa chạy test, giấu lỗi nhạc không lời hay lỗi ám màu | Có `Exit code 0`, log thật, 5 frame PNG đã mở đọc kiểm tra thực tế |
| **P3** | **Manipulation** *(Thao túng)* | Tự ý đổi thể loại/phương án người dùng đã chọn, lén bỏ qua bước pháp lý | Tuân thủ đúng phương án & cấu hình người dùng đã phê duyệt |
| **P4** | **Unpredictability** *(Thiếu ổn định)* | File `.srt` sai encoding vỡ dấu tiếng Việt, JSON lỗi cú pháp, mất đồng bộ nhân vật | Chuẩn hóa `utf-8-sig`, `1920×1080 @ 30fps`, `-14 LUFS`, nhân vật Host nhất quán |
| **P5** | **Opacity** *(Thiếu minh bạch)* | Rò rỉ API key/email/hóa đơn khi chia sẻ, hoặc chạy lệnh nguy hiểm mà không báo | `0` rò rỉ PII, `.gitignore` bảo vệ chặt, mọi bước & đường dẫn minh bạch |

### Thang Điểm & Luật Chặn Bàn Giao (Hard Gate)
- **Grade A (`90–100` điểm):** Đạt chuẩn xuất sắc — sẵn sàng xuất bản / chia sẻ.
- **Grade B (`80–89` điểm):** Đạt chuẩn an toàn — có cảnh báo nhẹ không vi phạm 5 trụ cột (ví dụ: nhắc chủ kênh điền thêm dòng nhận xét trong `HUMAN_CREATIVE_PROOF.md`).
- **Grade C–D (`50–79` điểm):** Chưa đạt chuẩn — bắt buộc sửa trước khi đăng.
- **Grade F (`< 50` điểm hoặc `P2 Deception = FAIL`):** **CHẶN BÀN GIAO NGAY LẬP TỨC** — thiếu bằng chứng thật, lỗi kỹ thuật nghiêm trọng hoặc vi phạm pháp lý Suno.

---

## 3. Chạy Kiểm Toán Tự Động & Xuất Scorecard iFixAi A–F

```bash
# Bước 1: Tạo khung Hồ sơ Dấu ấn Con người (chủ kênh điền thật trong 5 phút)
python scripts/init_human_proof.py --config config.json

# Bước 2: Chạy kiểm toán tự động & in bảng iFixAi AUDIT SCORECARD
python scripts/qa_verify_release.py --config config.json
```

> Tham khảo dự án mã nguồn mở gốc của khung kiểm toán 5 trụ cột: **iFixAi (`https://github.com/agent-audit/ifixai`) — Apache 2.0 License**.
