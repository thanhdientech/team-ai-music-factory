# 🎵 team-ai-music-factory — Bộ Công Cụ & Team Antigravity 4 Subagents Xây Kênh Nhạc AI Suno

> **Trọn bộ All-in-One chia sẻ cộng đồng (100% sạch PII):** Tự động điều khiển **Suno Pro/Premier** trên Chrome chính chủ tạo nhạc WAV có lời tiếng Việt, đồng bộ phụ đề từng mili-giây (**Aligned Lyrics 99%**), dựng Video Full HD 1080p GPU chống lỗi ảnh tĩnh, lưu sẵn **5 Lớp Chứng Cứ Bản Quyền Pháp Lý** và cài đặt **Team Antigravity 4 Subagents** chỉ với 1 click!

![Demo Thành Phẩm Video Nhạc AI 1080p](docs/demo_frame_01.png)

---

## 📚 TÀI LIỆU & VIDEO HƯỚNG DẪN ĐẦY ĐỦ (XEM TRƯỚC KHI BẮT ĐẦU)

| Tài nguyên | Đường dẫn trong Repo | Nội dung |
| :--- | :--- | :--- |
| 📘 **Sổ Tay PDF 7 Trang (A–Z)** | [`docs/HUONG_DAN_LAM_KENH_NHAC_AI_SUNO_A_Z.pdf`](docs/HUONG_DAN_LAM_KENH_NHAC_AI_SUNO_A_Z.pdf) | Dàn trang tạp chí: Kiến trúc 2 tầng, cài Extension Suno, chạy Tool 1080p, Pháp lý 5 lớp, Kháng cáo YPP & Team 4 Subagents |
| 🎬 **Video Hướng Dẫn 1080p (3m34s)** | [`docs/VIDEO_HUONG_DAN_LAM_KENH_NHAC_AI_SUNO_1080p.mp4`](docs/VIDEO_HUONG_DAN_LAM_KENH_NHAC_AI_SUNO_1080p.mp4) | Video trình chiếu trực quan Full HD có giọng đọc tiếng Việt AI33.pro + phụ đề đầy đủ 8 phần |
| 📖 **Quy trình sản xuất A–Z** | [`references/01_QUY_TRINH_SAN_XUAT_NHAC_AI_A_Z.md`](references/01_QUY_TRINH_SAN_XUAT_NHAC_AI_A_Z.md) | Quy trình 5 giai đoạn từ viết lời, Suno v6, edit video đến phát hành YouTube/Facebook/TikTok/Spotify |
| 🛡️ **Cẩm nang Pháp lý Suno 5 Lớp** | [`references/02_PHAP_LY_BAN_QUYEN_SUNO_5_LOP.md`](references/02_PHAP_LY_BAN_QUYEN_SUNO_5_LOP.md) | Quyền thương mại Pro/Premier, 5 lớp chứng cứ bản quyền, chống tự đánh Content ID & kịch bản kháng cáo YPP |
| 🤖 **Hướng dẫn tạo Team Subagent** | [`references/03_HUONG_DAN_TAO_TEAM_ANTIGRAVITY_SUBAGENT.md`](references/03_HUONG_DAN_TAO_TEAM_ANTIGRAVITY_SUBAGENT.md) | Cấu trúc Plugin Team Antigravity, cài đặt 1-click & cách tự viết thêm Subagent mới |
| ⚖️ **Chống Bịa Đặt & iFixAi Audit** | [`references/04_CHONG_BIA_DAT_VA_IFIXAI_AUDIT.md`](references/04_CHONG_BIA_DAT_VA_IFIXAI_AUDIT.md) | Quy trình 5 Chốt Chặn chống ảo giác + Kiểm toán độc lập 5 Trụ Cột iFixAi (P1–P5, Grade A–F) |
| 🎙️ **Bẻ Chất Giọng & Edit Zero-OOM (v1.2)** | [`references/05_KY_THUAT_BE_GIONG_VA_EDIT_ZERO_OOM.md`](references/05_KY_THUAT_BE_GIONG_VA_EDIT_ZERO_OOM.md) | Thoát giọng Suno đại trà (Mẫu A Nữ trầm khàn, Mẫu B Cổ Phong, Mẫu C Song ca Nam–Nữ), 5 bối cảnh & render `<200MB RAM` |
| 🛡️ **Tải 0-Quota Qua Tool Thứ 3 (v1.2.1)** | [`references/06_QUY_CHE_SUNO_0_LUOT_TAI_CHO_CAC_TEAM.md`](references/06_QUY_CHE_SUNO_0_LUOT_TAI_CHO_CAC_TEAM.md) | Bảo vệ hạn mức `60 lượt/tháng`: `--metadata-only` lưu 5 lớp `subscribed` (`0` lượt Suno) → tải MP3 ngoài (`usesuno.com`) → `--attach-external-audio` |
| ✍️ **Hồ Sơ Dấu Ấn Con Người** | [`templates/HUMAN_CREATIVE_PROOF.example.md`](templates/HUMAN_CREATIVE_PROOF.example.md) | Mẫu 5 điểm chạm thật (~10 phút/tập) chứng minh yếu tố con người cho YouTube YPP |

---

## 🤖 KIẾN TRÚC TEAM ANTIGRAVITY 4 SUBAGENTS (`No Self-Grading`)

| Vai trò | Subagent | Quyền & Nhiệm vụ chính |
| :---: | :--- | :--- |
| **1. LEADER** | [`agents/music-lyric-songwriter.md`](agents/music-lyric-songwriter.md) | Nghiên cứu ngách, khóa nhân vật Host (`UID01`), sáng tác lời gốc tiếng Việt (`Human Authorship`) & xuất `songs.json` |
| **2. SUNO OPERATOR** | [`agents/music-suno-operator.md`](agents/music-suno-operator.md) | Kết nối Chrome Extension Bridge, tạo Workspace theo tên kênh, nhập lời Lexical editor, tải WAV gốc + Aligned Lyrics & lưu 5 lớp bản quyền |
| **3. VIDEO PRODUCER** | [`agents/music-video-producer.md`](agents/music-video-producer.md) | Vẽ tranh minh họa, tạo Thumbnail `1280×720`, kiểm màu `--preview`, render MP4 1080p GPU (`-14 LUFS`) & xuất Metadata SEO |
| **4. QA AUDITOR** | [`agents/music-qa-legal-auditor.md`](agents/music-qa-legal-auditor.md) | **CHỈ ĐỌC (Cấm sửa file!)** — Chạy `ffprobe`, đo âm lượng, trích & soi 5 frame PNG bằng mắt thật, kiểm 5 lớp pháp lý & chấm Scorecard A–F |

### Cài đặt Team lên Antigravity chỉ với 1 Click
- **Windows:** Tải repo này về rồi nhấp đúp **`INSTALL_TEAM_ANTIGRAVITY.bat`** → khởi động lại Antigravity.
- **macOS / Linux:**
  ```bash
  git clone https://github.com/thanhdientech/team-ai-music-factory.git ~/.gemini/config/plugins/team-ai-music-factory
  ```

---

## ⚡ BẮT ĐẦU NHANH TRONG 5 PHÚT (CHẠY CLI HOẶC QUA ANTIGRAVITY)

### 1. Cài đặt môi trường
```bash
git clone https://github.com/thanhdientech/team-ai-music-factory.git
cd team-ai-music-factory
pip install -r requirements.txt
# Windows cài FFmpeg (nếu chưa có):
winget install Gyan.FFmpeg
```

### 2. Kết nối Chrome Extension điều khiển Suno Pro/Premier
1. Mở Chrome trên Profile đã đăng nhập **Suno Pro hoặc Premier**.
2. Vào `chrome://extensions/` → bật **Developer mode** → bấm **Load unpacked** → chọn thư mục `tools/browser-bridge/extension/`.
3. Chạy `tools/browser-bridge/server/start_bridge.bat` (giữ chạy nền tại cổng nội bộ `127.0.0.1:8766`).
4. Bấm icon Extension trên Chrome → đặt tên Profile (ví dụ: `my_suno`) → bấm **Lưu** → thấy đèn xanh **ĐÃ KẾT NỐI (Live)**.

### 3. Chạy dây chuyền sản xuất 1 tập Playlist 5 bài
```bash
# Bước 1: Tạo file cấu hình kênh & danh sách bài hát của bạn
copy templates\config.example.json config.json
copy templates\songs.example.json songs.json

# Bước 2A (Khuyên dùng — 0/60 lượt tải Suno): Tạo nhạc + lưu 5 lớp bản quyền API + Aligned Lyrics -> tải MP3 qua usesuno.com -> gắn SHA-256
python scripts/suno_vocal_batch.py --config config.json --songs songs.json --metadata-only
# (Dán các link trong LINK_TAI_NHAC_0_QUOTA.txt vào https://usesuno.com/vi/tools/downloader/ tải MP3 vào thư mục audio/)
python scripts/suno_vocal_batch.py --config config.json --songs songs.json --attach-external-audio

# Bước 2B (Tùy chọn tải WAV gốc chính thức trên Suno cho bài chủ lực — tốn 1/60 lượt tải/bài):
# python scripts/suno_vocal_batch.py --config config.json --songs songs.json

# Bước 3: Tạo Thumbnail YouTube 1280x720
python scripts/build_thumbnail.py --config config.json

# Bước 4: Xem trước 1 khung hình kiểm màu gốc (0 ám tím), rồi render Full HD 1080p GPU
python scripts/render_music_video.py --config config.json --preview
python scripts/render_music_video.py --config config.json

# Bước 5: Tạo Hồ sơ Minh chứng Yếu tố Con người (điền thật 5 phút) & Kiểm toán iFixAi Scorecard A-F
python scripts/init_human_proof.py --config config.json
python scripts/qa_verify_release.py --config config.json
```

---

## 🛡️ LƯU Ý PHÁP LÝ BẮT BUỘC KHI LÀM NHẠC AI SUNO

1. **Chỉ dùng Suno Pro/Premier trả phí chính chủ:** Bài tạo từ gói Free không có quyền thương mại và **không hồi tố** khi nâng cấp sau. Không dùng dịch vụ render Suno qua bên thứ 3.
2. **Bảo vệ 5 lớp tự động:** Luôn giữ Hóa đơn/Biên lai Stripe gốc + JSON sở hữu (`ownership_reason: "subscribed"`) + mã băm `SHA-256` file WAV + bản thảo lời tự viết (`HUMAN_LYRICS_ORIGINAL.txt`) + thư kháng cáo điền sẵn.
3. **YouTube Studio:** Luôn chọn **Altered or synthetic content (Nội dung AI) = Có (Yes)**.
4. **Phân phối Spotify/TikTok qua RouteNote:** **LUÔN BỎ TÍCH `YouTube Content ID`** để không tự đánh bản quyền chính kênh YouTube của bạn.
5. **Bảo mật khi đẩy Git:** File `.gitignore` đã chặn sẵn `config.json`, `songs.json`, `Invoice-*.pdf`, `Receipt-*.pdf`, `*.pem`, `legal/`, `output/` — tuyệt đối không tắt bộ lọc này.

---

## 📄 Giấy phép
Phát hành miễn phí cho cộng đồng theo giấy phép [MIT License](LICENSE).
