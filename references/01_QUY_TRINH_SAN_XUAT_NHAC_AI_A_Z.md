# 🎵 QUY TRÌNH XÂY DỰNG & SẢN XUẤT KÊNH NHẠC AI KIẾM TIỀN (A → Z)

## 1. Kiến Trúc Sản Xuất Khép Kín 5 Giai Đoạn

```
[1. Sáng tác lời gốc] ──► [2. Chrome Bridge → Suno Pro/Premier]
                                  │  • Tạo Workspace riêng theo kênh
                                  │  • Render nhạc có lời + Tải WAV gốc
                                  │  • Kéo Aligned Lyrics (khớp từng mili-giây)
                                  │  • Tự đóng gói 5 Lớp Chứng Cứ Bản Quyền
                                  ▼
[3. Vẽ tranh Host UID01] ─► [4. Edit Video FFmpeg GPU 1080p]
   & Thumbnail 1280x720           │  • Hạt bụi nắng colorkey (0 ám tím, chống ảnh tĩnh)
                                  │  • Sóng nhạc FFT thật + Tracklist vector + Phụ đề ASS
                                  │  • Crossfade 2s + Chuẩn hóa âm thanh -14 LUFS
                                  ▼
                         [5. QA Độc Lập & Phát Hành]
                           • ffprobe + soi 5 frame mắt thật + check 5 lớp bản quyền
                           • YouTube (Bật AI=Có) + Facebook + TikTok Shorts + RouteNote (TẮT Content ID)
```

---

## 2. Giai Đoạn 1 — Định Vị Kênh, Khóa Nhân Vật & Viết Lời Gốc

1. **Chọn ngách thế mạnh của Suno:** Indie Pop Acoustic Chữa Lành, Lofi Ballad, Folk có lời tiếng Việt hoặc tiếng Anh — đây là dòng Suno xử lý cấu trúc `[Verse] -> [Pre-Chorus] -> [Chorus] -> [Bridge] -> [Outro]` mượt và cảm xúc nhất.
2. **Khóa Nhân Vật Host (`UID01`):** Vẽ 1 ảnh Character Sheet 4 góc (Front, 3/4, Side, Back) cố định kiểu tóc, trang phục, phụ kiện (ví dụ: tai nghe retro, áo cardigan len) để mọi tập video đều giữ đồng nhất thương hiệu nghệ sĩ ảo.
3. **Chiến lược 2 tầng nội dung:**
   - **Tầng 1 — Video Bài Đơn (3–4 phút) & Shorts/Reels dọc (30–45s):** Cắt điệp khúc hay nhất đăng TikTok/Reels kéo lượt tìm kiếm về YouTube.
   - **Tầng 2 — Video Playlist / Compilation (15–70 phút):** Nối 5–20 bài hát cùng chủ đề kèm Chapters `00:00` để tích lũy nhanh 4.000 giờ xem YPP và bật Mid-roll Ads (video > 8 phút).
4. **Sáng tác lời bài hát có dấu ấn con người:** Điền toàn bộ lời và phong cách vào file `songs.json` (xem mẫu `templates/songs.example.json`).

---

## 3. Giai Đoạn 2 — Cài Extension Điều Khiển Suno & Tải WAV Tự Động

### 3.1. Cài đặt Chrome Extension (chỉ làm 1 lần)
1. Mở Chrome trên Profile đã đăng nhập **Suno Pro hoặc Premier**.
2. Truy cập `chrome://extensions/` → bật **Chế độ dành cho nhà phát triển (Developer mode)** ở góc trên bên phải.
3. Nhấn **Tải tiện ích đã giải nén (Load unpacked)** → chọn thư mục `tools/browser-bridge/extension/`.
4. Chạy `tools/browser-bridge/server/start_bridge.bat` (giữ cửa sổ đen chạy nền tại cổng `:8765/:8766`).
5. Bấm vào biểu tượng Extension **Antigravity Browser** trên thanh Chrome → đặt tên định danh Profile (ví dụ: `my_suno`) → bấm **Lưu** → thấy đèn xanh **ĐÃ KẾT NỐI (Live)**.

### 3.2. Chạy lệnh tạo nhạc & tải WAV gốc tự động
```bash
# 1. Sao chép file cấu hình mẫu và điền thông tin kênh của bạn
cp templates/config.example.json config.json
cp templates/songs.example.json songs.json

# 2. Chạy tự động: tạo Workspace -> gõ lời Lexical -> xác minh có giọng hát -> tải WAV + Aligned Lyrics + 5 Lớp Bản Quyền
python scripts/suno_vocal_batch.py --config config.json --songs songs.json
```

> **Kỹ thuật lõi đã xử lý sẵn trong tool:**
> - Ô lời bài hát của Suno v6 là **Lexical `[contenteditable='true']`** (không phải `<textarea>`). Tool tự gõ từng dòng kèm `Enter` để giữ đúng nhịp thơ/đoạn, sau đó tự kiểm tra API `make_instrumental == False` trước khi tải (chặn 100% lỗi nhầm sang nhạc không lời).
> - Luồng `.m4a` trên CDN của Suno v6 bị mã hóa; tool tự mở khóa bản hay nhất và tải thẳng file **WAV gốc không nén** qua S3 API chính thức, đồng thời gọi `/aligned_lyrics/v2/` lấy mốc thời gian hát chính xác từng mili-giây.

---

## 4. Giai Đoạn 3 — Vẽ Tranh Minh Họa, Tạo Thumbnail & Dựng Video 1080p

1. **Tạo bộ ảnh 16:9 (`1920×1080`):** Mỗi bài hát 1 khung cảnh riêng có nhân vật Host (`UID01`), cấm có chữ trong ảnh.
2. **Tạo Thumbnail `1280×720`:**
   ```bash
   python scripts/build_thumbnail.py --config config.json
   ```
3. **Xem trước 1 khung hình kiểm duyệt màu sắc (mất ~20 giây):**
   ```bash
   python scripts/render_music_video.py --config config.json --preview
   ```
   Mở ảnh `FINAL/PREVIEW_CHECK_FRAME.png` kiểm tra: màu tranh ấm đúng bản gốc (không ám tím), không ô vuông thiếu glyph, phụ đề rõ dấu tiếng Việt.
4. **Render Video Full HD 1080p (tự động nhận GPU NVIDIA / Intel QuickSync / AMD):**
   ```bash
   python scripts/render_music_video.py --config config.json
   ```

---

## 5. Giai Đoạn 4 & 5 — Kiểm Toán QA & Phát Hành Đa Nền Tảng

1. **Chạy QA Độc Lập trước khi đăng:**
   ```bash
   python scripts/qa_verify_release.py --config config.json
   ```
   Kiểm chứng `Exit code 0`, `1920×1080 @ 30fps`, âm lượng `-14 LUFS`, `.SRT` chuẩn `utf-8-sig`, mở soi toàn bộ ảnh trong `QA_FRAMES/` và xác nhận đủ 5/5 lớp bằng chứng bản quyền Suno.
2. **Đăng YouTube Studio:**
   - Chọn **Nội dung đã thay đổi hoặc tổng hợp (AI) = CÓ**.
   - Dán Tracklist Chapters (`00:00`, `03:29`...) từ `chapters_exact.json` vào Mô tả.
   - Tải kèm file `subtitles/Lyrics.srt` vào mục Phụ đề (CC) để tăng SEO.
3. **Phát hành Spotify / Apple Music / TikTok qua RouteNote (Miễn phí, giữ 85%):**
   - Ảnh bìa vuông `3000×3000 px`, chỉ chứa Tên Nghệ Sĩ & Tên Bài (không logo MXH/link web).
   - **CỰC KỲ QUAN TRỌNG:** Ở bước chọn cửa hàng phân phối, **BỎ TÍCH `YouTube Content ID`** để không tự đánh bản quyền kênh YouTube của chính mình!
