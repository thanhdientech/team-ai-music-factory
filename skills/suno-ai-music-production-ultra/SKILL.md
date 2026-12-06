---
name: suno-ai-music-production-ultra
description: "Quy trình sản xuất nhạc Suno AI ULTRA: Prompt 5-7 tầng, 200 vòng hòa thanh, bản quyền VN, UVR5 2-Pass, REAPER & 3 bước khử mùi AI."
group: "Sản Xuất Nhạc AI & Video"
---

# Quy Trình Sản Xuất Nhạc Suno AI ULTRA Toàn Tập (DP Music Academy SOP)

<!-- JAVIS_TRIGGER_ARCHIVE_START -->
## Khi nào dùng (Triggers & Ngữ cảnh kích hoạt đầy đủ)

> Bộ tri thức chuẩn hóa từ trọn bộ 75 bài khóa học **Suno AI ULTRA CAO CẤP (DP Music Academy)** dành cho AI Agent & Team 17 (`team-ai-music-factory`) khi cần tư vấn cài đặt phần mềm/plugin, viết Prompt 5 tầng & 7 thành phần, chọn vòng hòa thanh tạo Hit V-Pop, kiểm tra bản quyền âm nhạc Việt Nam 3 tầng, tách stem UVR5 2-Pass, mix REAPER, khử mùi AI bằng 4 VST miễn phí (TDR Nova, TDR Kotelnikov, LoudMax, Youlean), BandLab Mastering hoặc dùng Suno Cover TH03 hát lời mới theo giai điệu bất kỳ.
> TRIGGERS: "suno ultra", "dp academy", "dpacademy", "khử mùi ai", "khu mui ai", "3 bước khử mùi ai", "uvr5 2 pass", "tach stem uvr5", "kim vocal 2", "htdemucs_ft", "reaper setup", "tdr nova", "tdr kotelnikov", "loudmax", "youlean loudness", "bandlab mastering", "style prompt 5 tầng", "prompt 5 tang", "prompt 7 thanh phan", "nhạc thiền 5 trường phái", "bossa nova prompt", "vòng hòa thanh vpop", "200 vong hoa thanh", "bản quyền âm nhạc việt nam", "hai chủ của một bài hát", "cover hợp pháp", "suno cover giai điệu bất kỳ", "persona suno".
<!-- JAVIS_TRIGGER_ARCHIVE_END -->

- **Phụ lục Pháp lý & Checklist Bằng chứng (PDF 3 trang in ấn):** [`../../docs/01_HO_SO_PHAP_LY_VA_BANG_CHUNG_NHAC_AI_VN_2026.pdf`](../../docs/01_HO_SO_PHAP_LY_VA_BANG_CHUNG_NHAC_AI_VN_2026.pdf)

## 1. Bảng Điều Phối Tài Liệu Chuyên Sâu (`references/`)

| Chặng / Nghiệp vụ | Tệp tham chiếu (`references/`) | Nội dung cốt lõi |
| :--- | :--- | :--- |
| **0. Cẩm Nang Toàn Tập V2 (1 file đầy đủ)** | [`references/00-cam-nang-tong-hop-suno-ai-ultra-thuc-chien.md`](./references/00-cam-nang-tong-hop-suno-ai-ultra-thuc-chien.md) | Bản Markdown trọn bộ tương ứng PDF V2: 6 trường hợp sản xuất, Checklist 3 nhóm bằng chứng pháp lý (3.4) & Điều 225 BLHS (3.5). |
| **1. Công cụ, Repo & Setup** | [`references/01-cong-cu-tai-khoan-repo-va-setup-reaper-uvr5.md`](./references/01-cong-cu-tai-khoan-repo-va-setup-reaper-uvr5.md) | Link tải & GitHub UVR5 v5.6.0 (cài ổ C), REAPER WASAPI 512, 4 VST miễn phí, gói Suno Pro/Premier, cấu trúc thư mục & kiếm credit. |
| **2. Prompt 5 Tầng, Thiền, Bossa & Persona** | [`references/02-cong-thuc-prompt-5-tang-thien-bossanova-va-persona.md`](./references/02-cong-thuc-prompt-5-tang-thien-bossanova-va-persona.md) | Gemini 5 trường, Công thức 5 tầng không lời, 8 prompt 5 trường phái Thiền, 5 prompt Bossa Nova, 3 bước Persona, Song Editor & ULTRA TH03 Cover. |
| **3. Bản Quyền Âm Nhạc VN & Cover Hợp Pháp** | [`references/03-ban-quyen-am-nhac-vn-va-cover-phoi-lai-hop-phap.md`](./references/03-ban-quyen-am-nhac-vn-va-cover-phoi-lai-hop-phap.md) | Mô hình 3 tầng (SHTT 2022 + NĐ 134/2026), Hợp đồng Suno vs Pháp luật, 4 lỗi Suno chặn upload, 5 bước Cover sạch, cấm Content ID thuần AI. |
| **4. Hậu Kỳ UVR5 2-Pass & 3 Bước Khử Mùi AI** | [`references/04-hau-ky-uvr5-2pass-3-buoc-khu-mui-ai-va-mastering.md`](./references/04-hau-ky-uvr5-2pass-3-buoc-khu-mui-ai-va-mastering.md) | UVR5 Pass 1 `MDX-Net (Kim_Vocal_2)` + Pass 2 `Demucs (htdemucs_ft)`, chuỗi 4 VST miễn phí trên REAPER, BandLab Mastering & Render 320k/WAV. |
| **5. Nhạc Lý Ứng Dụng & Prompt 7 Thành Phần** | [`references/05-nhac-ly-nang-cao-va-prompt-engineering-7-thanh-phan.md`](./references/05-nhac-ly-nang-cao-va-prompt-engineering-7-thanh-phan.md) | Từ điển dịch 11 Module MT-201 → từ khóa Suno, mô hình 4 dải tần, 3 cách trị Masking (Register/Tiết tấu/Panning) & tư duy Viết cho Mix. |
| **6. Thư Viện 200 Vòng Hòa Thanh V-Pop** | [`references/06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md`](./references/06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) | Đầy đủ 200 vòng hợp âm (100 Trung cấp + 100 Cao cấp) cho 5 thể loại Ballad, Bolero, Jazz, R&B, Rock để nạp thẳng vào Suno. |

## 2. Quy Trình Thực Thi Nhanh 5 Bước Cho AI Agent

1. **Xác định trường hợp đầu vào:** Có lời (Vocal + Persona) / Không lời (5 Tầng, Thiền, Bossa Nova) / Cover hợp pháp / Ép hát theo giai điệu có sẵn (ULTRA TH03).
2. **Thiết kế Prompt & Hòa âm:** Đọc `references/02`, `05`, `06` để chọn vòng hòa thanh, Mode/BPM, 5–7 thành phần prompt, Structure Metatags và `Exclude Styles`.
3. **Kiểm tra chốt pháp lý VN trước khi sản xuất:** Đối chiếu `references/03` (3 tầng bản quyền, gói Suno trả phí + lượt download hợp lệ, lưu dấu vết đóng góp con người, tuyệt đối cấm Content ID nhạc thuần AI).
4. **Hướng dẫn / Thực thi hậu kỳ khử mùi AI:** Đọc `references/04` áp đúng **UVR5 2-Pass** → **REAPER 4-track** → **3 Bước Khử Mùi AI (`TDR Nova` → `TDR Kotelnikov` → `LoudMax -1.0 dB` → `Youlean -12/-14 LUFS`)** hoặc **BandLab Mastering**.
5. **Xuất file & lưu hồ sơ nguồn gốc:** Xuất WAV 24-bit / MP3 320 kbps, lưu `.RPP` + lời gốc + ảnh chụp ToS Suno tại ngày tạo.
