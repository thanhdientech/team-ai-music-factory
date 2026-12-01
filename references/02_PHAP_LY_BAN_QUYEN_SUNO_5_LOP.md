# 🛡️ CẨM NANG BẢO VỆ PHÁP LÝ & BẢN QUYỀN ÂM NHẠC AI SUNO (CHUẨN 5 LỚP)

> Tài liệu này tập trung 100% vào **khung pháp lý, lưu trữ chứng cứ và kịch bản kháng cáo** giúp kênh nhạc AI của bạn trụ vững trước tranh chấp **YouTube Content ID** và kỳ xét duyệt bật kiếm tiền **YouTube Partner Program (YPP)**.

---

## 1. Ba Nguyên Tắc Pháp Lý Cốt Lõi Về Suno AI

| Vấn đề | Quy định thực tế | Hành động bắt buộc |
| :--- | :--- | :--- |
| **Gói Free vs Pro/Premier** | Theo Điều khoản Dịch vụ (ToS) của Suno: **Chỉ bài hát tạo trong thời gian đang trả phí (Pro / Premier)** mới thuộc quyền sở hữu & sử dụng thương mại của bạn. **Nâng cấp sau KHÔNG có hiệu lực hồi tố** cho các bài đã tạo lúc dùng gói Free. | Chỉ render bài hát thương mại khi gói Pro/Premier đang `is_active: true`. Lưu hóa đơn & biên lai Stripe gốc cho mọi kỳ gia hạn. |
| **Bản quyền con người (`Human Authorship`)** | Luật bản quyền Hoa Kỳ và nhiều quốc gia không cấp bảo hộ bản quyền độc quyền cho tác phẩm 100% do AI tự sinh ngẫu nhiên. Tuy nhiên, **ca từ (lyrics) do con người tự sáng tác/biên tập** và **tác phẩm video biên tập tổng hợp** vẫn được bảo hộ. | Tự viết/biên tập lời bài hát gốc, lưu file `HUMAN_LYRICS_ORIGINAL.txt` có ngày giờ tạo trước khi render Suno, và làm video có giá trị biên tập cao. |
| **Chính sách YouTube YPP (`Inauthentic Content`)** | YouTube cho phép bật kiếm tiền nội dung có sử dụng AI **nếu có sự sáng tạo của con người** và **không phải nội dung lặp lại/ảnh tĩnh sản xuất hàng loạt**. Khai báo AI = Có **KHÔNG** làm giảm đề xuất hay cản trở YPP. | Luôn tích **Altered/Synthetic Content = Có**, đầu tư hình ảnh chuyển động + sóng nhạc + phụ đề đồng bộ + Tracklist rõ ràng. |

---

## 2. Hệ Thống Chứng Cứ Bản Quyền 5 Lớp (Lưu Tự Động Cho Mỗi Bài Hát)

Mỗi bài hát được tạo bằng `scripts/suno_vocal_batch.py` đều tự động lưu trọn bộ **5 lớp chứng cứ** vào cả thư mục tập video (`suno_copyright_evidence/<song_id>/`) và kho tổng (`copyright_vault_dir`):

| Lớp | Tệp chứng cứ | Ý nghĩa pháp lý khi kháng cáo |
| :---: | :--- | :--- |
| **Lớp 1** | `Invoice-*.pdf` + `Receipt-*.pdf` | Chứng từ thanh toán Stripe chính thức đứng tên bạn, chứng minh thời hạn gói Pro/Premier bao trùm ngày tạo bài hát. |
| **Lớp 2** | `raw_clip_metadata.json` + `raw_billing_snapshot.json` | Dữ liệu JSON gốc từ server `studio-api.prod.suno.com` ghi rõ `"ownership": {"ownership_reason": "subscribed"}`, `"is_download_unlocked": true`, `"created_at"` và `"commercial_rights"`. |
| **Lớp 3** | `audio_sha256_ffprobe.json` | Mã băm mật mã **`SHA-256`** + thông số `ffprobe` của file WAV gốc tải từ Suno — khóa đối chứng bit-for-bit với âm thanh trong video YouTube. |
| **Lớp 4** | `HUMAN_LYRICS_ORIGINAL.txt` + URL `https://suno.com/song/<uuid>` | Bằng chứng phần lời do con người sáng tác & bài hát nằm đúng Workspace tên kênh trên tài khoản chính chủ. |
| **Lớp 5** | `CONTENT_ID_DISPUTE_READY_EN.txt` | Thư kháng cáo Content ID bằng tiếng Anh đã điền sẵn mọi mã số (Invoice, Receipt, Song UUID, Creation UTC, SHA-256) — gặp khiếu nại là copy-paste gửi ngay. |

---

## 3. Bẫy Chết Người Cần Tránh Tuyệt Đối

1. **Bẫy Tự Đánh Bản Quyền Trên RouteNote / DistroKid:**
   - Khi đăng nhạc lên Spotify/TikTok qua RouteNote, nếu bạn **lỡ tích chọn `YouTube Content ID`**, hệ thống sẽ tự động gắn cờ đòi doanh thu trên chính video YouTube của bạn (và có nguy cơ bị từ chối vì nhạc AI bị hạn chế đăng ký Content ID toàn cầu).
   - **Luật sắt:** LUÔN **BỎ TÍCH `YouTube Content ID`** (chỉ chọn Spotify, Apple Music, TikTok/ByteDance, Meta/Facebook, Amazon Music...).
2. **Bẫy Render Qua Bên Thứ 3 (Relay / Tool Không Chính Chủ):**
   - Khi xảy ra tranh chấp, bạn **không có** Invoice, không có tài khoản Suno sở hữu UUID bài hát → 100% thua kiện. Luôn chạy trực tiếp trên trình duyệt đăng nhập tài khoản trả phí của chính bạn.
3. **Bẫy Dùng Lại Bài Tạo Lúc Gói Free:**
   - Tuyệt đối xóa hoặc tách riêng mọi bài hát từng tạo ở gói Free, không đưa vào kênh thương mại.

---

## 4. Kịch Bản Video Kháng Cáo YPP (Dưới 5 Phút — Nếu Bị Quét Nhầm `Inauthentic Content`)

Nếu kênh đủ 1.000 Sub & 4.000h nhưng bị YouTube tạm từ chối YPP do nhầm là nội dung tự động hàng loạt, hãy quay 1 video kháng cáo (chế độ **Không công khai / Unlisted**, dưới **5 phút**) theo đúng 4 phần sau:

1. **0:00 – 0:30 (Bắt buộc):** Mở trực tiếp trang chủ kênh YouTube của bạn, đọc rõ tên kênh và **URL kênh đầy đủ** (`https://www.youtube.com/@TenKenhCuaBan`).
2. **0:30 – 1:45 (Chứng minh sáng tác & bản quyền thương mại):** Mở file `HUMAN_LYRICS_ORIGINAL.txt` giới thiệu quá trình bạn tự viết lời tiếng Việt → Mở trang Suno Workspace chính chủ cho thấy gói trả phí (che thông tin thẻ ngân hàng) và danh sách bài hát đứng tên bạn.
3. **1:45 – 3:30 (Chứng minh biên tập hậu kỳ sáng tạo):** Mở thư mục dự án gồm 5 tranh minh họa nhân vật Host, file `Lyrics.ass`, script biên tập `render_music_video.py` / timeline dựng video cho thấy bạn tự thiết kế giao diện Tracklist, sóng nhạc FFT, đồng bộ từng câu hát và mastering âm thanh `-14 LUFS`.
4. **3:30 – 4:30 (Cam kết minh bạch):** Cho xem màn hình YouTube Studio nơi bạn đã bật đầy đủ **Altered/Synthetic Content = Yes** và trình bày giá trị chữa lành cho cộng đồng người nghe.

---

## 5. 10 Điều Răn Pháp Lý Khi Làm Kênh Nhạc AI Suno

1. **Chỉ dùng Suno Pro/Premier trả phí chính chủ** — cấm dùng gói Free hoặc dịch vụ bên thứ 3.
2. **1 Kênh = 1 Workspace riêng trên Suno** — đặt tên bài theo chuẩn `<Channel>_Ep<XX>_V<YY>_<TenBai>` để tra cứu trong 1 giây.
3. **Lưu trọn bộ Hóa đơn + Biên lai Stripe gốc** cho mọi chu kỳ thanh toán.
4. **Tự viết & lưu bản thảo lời bài hát** trước khi đưa vào Suno.
5. **Chỉ tải bản WAV/MP3 chính thức** từ tài khoản đã mở khóa (`is_download_unlocked = true`) và lưu kèm mã băm `SHA-256`.
6. **Không bao giờ dùng ảnh tĩnh 100%** — luôn có hiệu ứng chuyển động + sóng nhạc + lời hát đồng bộ.
7. **Luôn khai báo `AI = Có`** trong YouTube Studio cho mọi video dài và Shorts.
8. **Luôn bỏ tích `YouTube Content ID`** khi phân phối qua RouteNote / nhà phân phối nhạc số.
9. **Không mua view/sub, không chạy quảng cáo kéo YPP** (không được tính giờ xem YPP và làm hỏng tệp khán giả tự nhiên).
10. **Giữ sạch tuyệt đối bản quyền hình ảnh & font chữ** (dùng ảnh tự tạo + font mã nguồn mở/bản quyền hợp lệ như Roboto, Montserrat, Be Vietnam Pro).
