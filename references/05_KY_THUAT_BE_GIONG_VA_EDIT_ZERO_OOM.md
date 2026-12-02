# KỸ THUẬT BẺ CHẤT GIỌNG SUNO V6 (THOÁT GIỌNG AI ĐẠI TRÀ) & EDIT VIDEO 5 BỐI CẢNH ZERO-OOM (`v1.2`)

> Tài liệu tổng kết kỹ thuật thực chiến đã kiểm chứng thành công trên kênh **An (`@AnMusic` Tập 02 — 5 bối cảnh phòng trà đêm, Mẫu A + Mẫu C)** và **Cổ Phong Chill (`@CoPhongChillVN` Tập 01 — Cổ Phong Trung Hoa lời Việt)**.

---

## 1. Tại Sao Giọng Suno Hay Bị "Đại Trà" & Nguyên Lý Bẻ Chất Giọng Vật Lý

Khi viết prompt chung chung như `gentle soft female vocal`, Suno v6 tự rơi về **chất giọng pop nữ bóng bẩy mặc định** giống 90% kênh nhạc AI khác trên YouTube.

**Nguyên lý bẻ chất giọng thành công 100% (không cần đọc xác minh tiếng Anh):**
1. **Mô tả đặc tính vật lý & "khuyết điểm tự nhiên" của giọng hát live:** thêm `close-mic live acoustic room`, `audible natural breath`, `raw unpolished human imperfections`, `zero autotune`, `no bright pop sheen`.
2. **Dùng đúng `gender_click` theo từng bài trong `songs.json`:**
   - Bài đơn ca nữ (`Mẫu A`, `Mẫu B`): `"gender_click": "Female"`.
   - Bài song ca nam–nữ (`Mẫu C`): `"gender_click": null` *(TUYỆT ĐỐI không ép chọn `Female` để Suno tạo đối đáp Nam Baritone + Nữ Alto thật!)*.
3. **Khóa giọng thành Private Persona (`...` → `Create` → `Voice`):** Sau khi tạo ra 1 bản có màu giọng "đắt" nhất, bấm dấu `...` → `Create` → `Voice` → chọn `Private` để giữ nhất quán 1 ca sĩ xuyên suốt các tập sau *(không cần qua bước đọc câu tiếng Anh xác minh micro)*.

---

## 2. Bộ 3 Công Thức Prompt Vật Lý Đã Kiểm Chứng (Mẫu A · Mẫu B · Mẫu C)

### Mẫu A — Nữ Trầm Khàn Phòng Trà (`Smoky Husky Contralto Live`)
- **Hợp với:** Acoustic Chữa Lành, Indie Phòng Trà đêm khuya, nhạc tâm sự ru ngủ.
- **Cài đặt `songs.json`:** `"gender_click": "Female"`
- **Style Prompt chuẩn:**
```text
deep warm smoky contralto female vocal, slightly husky raspy intimate voice, close-mic live acoustic room recording, audible natural breath, raw unpolished human imperfections, gentle nylon guitar fingerpicking, subtle warm upright bass, zero autotune, no bright pop sheen, slow 72 BPM, soulful Vietnamese indie folk ballad, no male vocals
```
- **Thẻ trong Lyrics:** `[Verse 1 - Deep Smoky Husky Contralto Female Vocal, Natural Breath]`, `[Chorus - Soulful Smoky Husky Contralto Female Vocal, Zero Autotune]`, `[Outro - Whispered Raw Husky Female Vocal]`.

### Mẫu B — Nữ Cổ Phong Luyến Láy Cổ Điển (`Ethereal GuFeng Xiqu Inflection`)
- **Hợp với:** Nhạc Cổ Phong Trung Hoa lời Việt (Cổ Tranh Guzheng, Sáo trúc Dizi, Tỳ Bà Pipa, Đàn Nhị Erhu).
- **Cài đặt `songs.json`:** `"gender_click": "Female"`
- **Style Prompt chuẩn:**
```text
ethereal delicate high-alto female vocal, subtle traditional Chinese xiqu opera inflection, fragile airy head-voice vibrato, haunting ancient storytelling timbre, expressive ornaments, solo guzheng harp and bamboo dizi flute, misty courtyard acoustic resonance, slow 74 BPM, authentic Chinese GuFeng ballad, unpolished organic vocal texture, no modern pop vocals, no male vocals
```
- **Thẻ trong Lyrics:** `[Verse 1 - Ethereal Fragile Female Vocal, Traditional Chinese Inflection]`, `[Chorus - Delicate Airy Vibrato Female Vocal, Haunting Ancient Timbre]`.

### Mẫu C — Song Ca Nam Trầm Khàn & Nữ Trầm Ấm (`Gravelly Baritone + Smoky Alto Duet`)
- **Hợp với:** Cả Acoustic Chữa Lành lẫn Cổ Phong Chill — tạo điểm nhấn đối thoại cực giàu cảm xúc, khán giả rất khó nhận ra nhạc AI.
- **Cài đặt `songs.json`:** `"gender_click": null` *(bắt buộc để `null`!)*
- **Style Prompt chuẩn:**
```text
intimate duet ballad featuring deep warm gravelly baritone male vocal and soft smoky alto female vocal alternating verses and harmonizing softly on chorus, close-mic raw acoustic live session, warm nylon guitar, soft cello, subtle rain ambiance, natural human breaths, 74 BPM, zero pop autotune, deeply emotional Vietnamese indie chill storytelling
```
- **Thẻ trong Lyrics:**
  - `[Verse 1 - Deep Warm Gravelly Baritone Male Vocal]`
  - `[Verse 2 - Soft Smoky Alto Female Vocal]`
  - `[Chorus - Gentle Male Baritone & Female Alto Harmony Duet]`
  - `[Outro - Soft Whispered Duet Harmony]`

> **Công thức phối Album 5 bài cuốn nhất (đã kiểm chứng trên Tập 02):** Xen kẽ **3 bài Mẫu A** (Bài 01, 03, 05) và **2 bài Mẫu C Song ca** (Bài 02, 04) → giữ được nhận diện giọng chủ đạo của kênh mà nghe liên tục 20 phút không hề bị đều hay chán!

---

## 3. Kỹ Thuật Edit Video 5 Bối Cảnh Sinh Động & Zero-OOM Segmented Pipeline (`v1.2`)

### 3.1. Luật 5 Bối Cảnh Độc Lập — 1 Nhân Vật Đồng Nhất (`UID01`)
- Không dùng lặp lại 1 bối cảnh suốt 20 phút: giữ nguyên 1 nhân vật Host nhất quán (`UID01`: cùng khuôn mặt, trang phục, phụ kiện nhận diện), nhưng **mỗi bài hát đổi 1 không gian kể chuyện khác nhau** khớp đúng ca từ (VD: Quán cà phê góc phố đêm → Trú mưa mái hiên → Bàn viết nhật ký bên cửa sổ trăng → Chuyến xe buýt đêm cuối → Ngủ bình yên bên đèn ngủ).
- Khóa chiều dài `channel.tagline <= 22 ký tự` (VD: `Indie Chill VN`, `Cổ Phong Lời Việt`) để không bao giờ tràn viền pill góc trên trái hoặc đè lên nhân vật trên Thumbnail `1280×720`.

### 3.2. Kiến Trúc Render Tách Phân Đoạn Siêu Nhẹ RAM (`--mode segmented`, Mặc Định từ v1.2)
- **Vấn đề cũ khi ghép 1 lệnh `xfade` 5 ảnh PNG bằng `-loop 1`:** FFmpeg mở đồng thời 5 bộ giải mã PNG đa luồng, ngốn `3–4 GB RAM` (dễ văng `Cannot allocate memory` / `WinError 1455` trên máy 16 GB RAM); đồng thời `h264_qsv` trên Intel Windows đôi khi gặp lỗi driver `Invalid FrameType:0` khi nhận stream lặp tổng hợp.
- **Giải pháp Zero-OOM (`render_music_video.py --mode segmented` — tốn `< 200 MB RAM`):**
  1. Dựng `Master_Loudnorm.wav` (`-14 LUFS`, crossfade âm thanh `2.0s`), `Lyrics.srt` (`utf-8-sig`), `Lyrics.ass`, 5 `scene_card_01..05.png`, `fireflies_12s_loop.mp4`, và `visualizer_strip.mp4` (tự động tái sử dụng nếu đã có sẵn).
  2. Cắt `Lyrics.ass` (dịch mốc thời gian `-seg_start`) và cắt `visualizer_strip.mp4` (`-ss seg_start -t seg_dur`) khớp từng mili-giây cho từng phân đoạn `seg_01..seg_05`.
  3. Render lần lượt từng phân đoạn bằng **`loop=loop=-1:size=1:start=0`** (giải mã mỗi PNG **1 lần duy nhất** thay vì 30 lần/giây!) + `colorkey` (0 ám tím) + `libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -threads 4` + fade mượt `0.8s` tại điểm giao nhau.
  4. Nếu mất điện hoặc gián đoạn giữa chừng, chạy lại lệnh sẽ **tự kiểm tra `ffprobe` từng `seg_XX.mp4` đã xong để bỏ qua (auto-resume)**!
  5. Cuối cùng chạy `ffmpeg -f concat -c:v copy` ghép 5 phân đoạn **lossless không nén lại hình** + mux `Master_Loudnorm.wav` (`AAC 320k / 48kHz`, `+faststart`) ra file MP4 1080p hoàn chỉnh!

---

## 4. Chiến Lược Tách Kênh Khi Thử Nghiệm Nhiều Thể Loại (Acoustic vs Cổ Phong)
- Không trộn lẫn lâu dài 2 dòng nhạc khác tệp khán giả (VD: *Indie hiện đại* vs *Cổ Phong Hán phục*) trên cùng 1 kênh vì sẽ đánh nhau CTR Thumbnail và nhiễu thuật toán đề xuất.
- Cách chuẩn: **Tách 2 Brand Account độc lập** (1 kênh chuyên Acoustic Chữa Lành, 1 kênh chuyên Cổ Phong Trung Hoa lời Việt) để chạy đua dữ liệu thật công bằng ngay từ Video #1.
