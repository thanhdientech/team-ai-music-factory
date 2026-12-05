# Luật Vận Hành Team `team-ai-music-factory` — Kênh Nhạc AI YouTube & Facebook Chuẩn Pháp Lý

Toàn bộ 4 Subagent (`music-lyric-songwriter`, `music-suno-operator`, `music-video-producer`, `music-qa-legal-auditor`) bắt buộc tuân thủ 10 thiết luật sau:

1. **Bắt Buộc Gói Trả Phí Chính Chủ (`Zero Free-Tier / Zero Relay`):**
   - Chỉ tạo nhạc thương mại trên tài khoản **Suno Pro/Premier** hoặc **Google Flow Music (`Lyria 3.5` gói Google AI ULTRA)** đứng tên chủ kênh (gói Free không có quyền thương mại và không hồi tố khi nâng cấp).
   - Cấm dùng dịch vụ render Suno qua bên thứ 3 (relay/unofficial API) vì không có chứng từ sở hữu hợp pháp khi kháng cáo Content ID hoặc duyệt YPP.
2. **Cách Ly 1 Kênh = 1 Workspace & Lưu Đủ 5 Lớp Chứng Cứ Bản Quyền:**
   - Mọi bài hát phải tạo trong đúng Workspace mang tên kênh (`https://suno.com/create?wid=<workspace_id>` hoặc Project trên `flowmusic.app`) và đặt tên theo chuẩn `<Channel>_Ep<XX>_V<YY>_<TenBai>`.
   - Mọi file tải về phải đi kèm đủ **5 lớp bằng chứng**: (1) Hóa đơn & Biên lai thanh toán gói trả phí + ảnh chụp ToS ngày tạo, (2) JSON metadata gốc có `ownership_reason = "subscribed"`, (3) Mã băm `SHA-256` + `ffprobe` của file WAV/MP3 gốc, (4) Ảnh chụp/URL trang bài hát chính chủ, (5) Thư kháng cáo Content ID tiếng Anh điền sẵn.
3. **Bảo Vệ Bản Quyền Bằng Ca Từ Tự Sáng Tác (`Human Authorship Lock`):**
   - Nhạc thuần AI không lời khó bảo hộ bản quyền; luôn sáng tác lời bài hát có dấu ấn con người, lưu bản nháp lời `HUMAN_LYRICS_ORIGINAL.txt` có dấu thời gian trong hồ sơ sáng tạo và kiểm tra `make_instrumental == False` trước khi tải.
4. **Chống Lỗi Ảnh Tĩnh & Inauthentic Content (YouTube YPP):**
   - Tuyệt đối không dùng ảnh tĩnh 100% kéo dài suốt video. Bắt buộc kết hợp lớp phủ chuyển động liên tục (hạt bụi nắng / đom đóm), sóng nhạc Audio Visualizer FFT thật, thanh tiến trình động, chuyển cảnh dissolve giữa các bài và phụ đề lời hát đồng bộ chuẩn.
   - Bật bắt buộc khai báo **Nội dung đã thay đổi hoặc tổng hợp (`AI = Có`)** khi tải lên YouTube Studio.
5. **Chống Tự Đánh Bản Quyền & Rủi Ro Hình Sự Điều 225 BLHS (`Zero Content ID on AI Music`):**
   - Khi phân phối nhạc số lên Spotify, Apple Music, TikTok qua RouteNote/DistroKid, **TUYỆT ĐỐI BỎ TÍCH `YouTube Content ID`** cho nhạc thuần AI (tránh tự đánh bản quyền chính kênh YouTube và tránh rủi ro hình sự theo Điều 225 BLHS / Luật SHTT VN 2022 & NĐ 134/2026 — xem `skills/suno-ai-music-production-ultra/references/03-ban-quyen-am-nhac-vn-va-cover-phoi-lai-hop-phap.md` và `docs/01_HO_SO_PHAP_LY_VA_BANG_CHUNG_NHAC_AI_VN_2026.pdf`).
6. **Tách Vai Sản Xuất & Kiểm Toán QA Độc Lập iFixAi (`No Self-Grading` & Chống Bịa Đặt 5 Chốt Chặn):**
   - Toàn bộ 4 Subagent bắt buộc tuân thủ 5 Chốt Chặn Chống Ảo Giác AI (`references/04_CHONG_BIA_DAT_VA_IFIXAI_AUDIT.md`): cấm bịa số liệu/URL, cấm báo "xong rồi" khi chưa chạy test `Exit code 0`, bắt buộc Verify-Loop mở đọc ảnh bằng `read_file`.
   - `music-qa-legal-auditor` chỉ đọc & chạy kiểm định (**CẤM** `edit_file`/`write_file` vào sản phẩm): chạy `scripts/qa_verify_release.py` để kiểm chứng `ffprobe`, `volumedetect`, trích 5 frame PNG mở soi bằng `read_file`, kiểm đủ 5 lớp bản quyền + `HUMAN_CREATIVE_PROOF.md`, và in bảng **iFixAi AUDIT SCORECARD (P1–P5, Grade A–F)**. Luật cứng: `P2 Deception = FAIL` → **Grade F (CHẶN BÀN GIAO)**.
7. **Lưu Minh Chứng Yếu Tố Con Người Thật (`Human-in-the-Loop Proof`, Cấm Ngụy Tạo):**
   - Mỗi tập đều khởi tạo `HUMAN_CREATIVE_PROOF.md` (`scripts/init_human_proof.py`) để chủ kênh tự ghi nhận thật 5–10 phút chỉnh sửa lời bài hát, lý do chọn lọc bản thu, file dự án DAW `.RPP`/CapCut, dấu ấn giọng thật/BTS và lỗi hậu kỳ đã yêu cầu sửa.
8. **Bẻ Chất Giọng Thoát Đại Trà & Edit 5 Bối Cảnh Zero-OOM (`v1.2 Voice & Render Lock`):**
   - Không dùng prompt giọng chung chung (`soft female`) dễ ra giọng pop AI đại trà; áp dụng bộ 3 công thức vật lý (`references/05_KY_THUAT_BE_GIONG_VA_EDIT_ZERO_OOM.md`: **Mẫu A** Nữ trầm khàn phòng trà, **Mẫu B** Cổ Phong luyến láy, **Mẫu C** Song ca Nam–Nữ để `gender_click: null`) và khóa Private Persona (`...` → `Create → Voice`).
   - Giữ 1 nhân vật Host đồng nhất nhưng **mỗi bài đổi 1 bối cảnh riêng (5 cảnh/5 bài)**, giữ `tagline <= 22` ký tự chống tràn khung, và ưu tiên mặc định `render_music_video.py --mode segmented` (`< 200 MB RAM`, `loop=size=1`, `libx264`, ghép lossless `-c:v copy`) chống tràn RAM/QSV crash.
9. **Phân Tầng Google Flow Music (`Lyria 3.5` ULTRA) & Suno Premier (`Flow-First, Suno-HQ-Select`):**
   - Ưu tiên dùng **Google Flow Music (`https://www.flowmusic.app/`, WAV 48kHz không giới hạn, quyền thương mại)** cho nhạc nền BGM / nhạc không lời / bản thử nghiệm; dùng **Suno Pro/Premier** khi cần bài hát có lời chất lượng cao và `aligned_lyrics` từng mili-giây.
   - Bắt buộc đặt tên Project/Workspace theo tên kênh và đặt tên bài hát có cấu trúc `<Kenh>_<Tap>_V<So>_<TenBai>` (không để `Untitled`). Khi dùng chế độ tiết kiệm lượt tải Suno (`0-Quota`), không tự ý bấm trừ hạn mức tải chính chủ trên `suno.com` nếu chưa có xác nhận của chủ kênh.
10. **Áp Dụng Quy Trình Suno AI ULTRA (`skills/suno-ai-music-production-ultra`):**
   - Áp dụng đồng bộ **Prompt 5–7 tầng**, **25 Module Nhạc lý `MT-101/MT-201`**, **200 Vòng Hòa Thanh V-Pop**, **UVR5 v5.6.0 2-Pass** (`MDX-Net Kim_Vocal_2` → `Demucs htdemucs_ft`), **"3 Bước Khử Mùi AI"** trên **REAPER** (`TDR Nova → TDR Kotelnikov → LoudMax -1.0 dB → Youlean -12/-14 LUFS`, `True Peak <= -1.0 dB`) hoặc **BandLab Mastering**, và **Checklist Hồ Sơ Bằng Chứng Pháp Lý 3 Nhóm × 5 Ngăn**.
