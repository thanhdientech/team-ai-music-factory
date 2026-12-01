# 🤖 HƯỚNG DẪN TẠO & VẬN HÀNH TEAM ANTIGRAVITY 4 SUBAGENTS (`team-ai-music-factory`)

Tài liệu này hướng dẫn cách biến toàn bộ quy trình làm kênh nhạc AI thành một **Phòng Ban 4 Subagents Độc Lập trên Google Antigravity**, có phân vai rõ ràng, tự kiểm toán lẫn nhau (`No Self-Grading`) và tái sử dụng cho mọi kênh nhạc mới.

---

## 1. Kiến Trúc Team 4 Subagents (Tách Vai Chống Ảo Giác & Lỗi Sản Xuất)

```
                      ┌──────────────────────────┐
                      │   AGENT CHÍNH (BẠN GIAO) │
                      └────────────┬─────────────┘
         ┌─────────────────────────┼─────────────────────────┐
         ▼                         ▼                         ▼
┌───────────────────┐   ┌───────────────────────┐   ┌──────────────────────┐
│ 1. LEADER         │   │ 2. SUNO OPERATOR      │   │ 3. VIDEO PRODUCER    │
│ music-lyric-      │──►│ music-suno-operator   │──►│ music-video-producer │
│ songwriter        │   │ • Điều khiển Chrome   │   │ • Vẽ tranh UID01     │
│ • Ngách & Persona │   │ • Tạo Workspace Suno  │   │ • Thumbnail 1280x720 │
│ • Viết lời gốc VN │   │ • Tải WAV + Lyrics    │   │ • Render 1080p GPU   │
│ • Xuất songs.json │   │ • Lưu 5 lớp bản quyền │   │ • Xuất Metadata SEO  │
└───────────────────┘   └───────────────────────┘   └──────────┬───────────┘
                                                               │
                                                               ▼
                                                    ┌──────────────────────┐
                                                    │ 4. INDEPENDENT QA    │
                                                    │ music-qa-legal-      │
                                                    │ auditor (CHỈ ĐỌC!)   │
                                                    │ • ffprobe + volume   │
                                                    │ • Soi 5 frame thật   │
                                                    │ • Check 5 lớp pháp lý│
                                                    │ • Chấm Scorecard A-F │
                                                    └──────────────────────┘
```

### Tại sao phải tách thành 4 Subagent thay vì 1 Agent làm tất cả?
- **Tiết kiệm ngữ cảnh (Context Window):** Mỗi Subagent chỉ nạp đúng công cụ và chuyên môn của mình, không bị loãng hướng dẫn khi sản xuất playlist dài 5–20 bài.
- **Tường lửa QA độc lập (`No Self-Grading`):** `music-qa-legal-auditor` **KHÔNG được cấp tool `edit_file` / `write_file`** — chỉ có `read_file` và `run_command` nên không thể sửa giấu lỗi hay tự chấm đạt. Nếu phát hiện lỗi (như ám tím YUV, thiếu giọng hát, thiếu chứng cứ bản quyền), Auditor bắt buộc trả về đúng Agent phụ trách sửa lại.

---

## 2. Cấu Trúc Chuẩn Của Một Plugin Team Antigravity

Mỗi Team trên Antigravity là một thư mục nằm trong **`%USERPROFILE%\.gemini\config\plugins\<ten-team>\`** (trên Windows) hoặc **`~/.gemini/config/plugins/<ten-team>/`** (macOS/Linux):

```text
team-ai-music-factory/
├── plugin.json                     # Khai báo tên, phiên bản, mô tả Team
├── rules/
│   └── AGENTS.md                   # 6 thiết luật tự động nạp vào MỌI Subagent trong Team
├── agents/                         # Định nghĩa từng Subagent (YAML frontmatter + System Prompt)
│   ├── music-lyric-songwriter.md
│   ├── music-suno-operator.md
│   ├── music-video-producer.md
│   └── music-qa-legal-auditor.md
├── skills/
│   └── ai-music-youtube-factory/
│       └── SKILL.md                # Skill SOP chuẩn (UTF-8 0 BOM, description <= 145 ký tự)
├── references/                     # Kho tri thức chuyên sâu (Quy trình, Pháp lý, Hướng dẫn Team)
├── scripts/                        # Các công cụ Python tự động hóa (Suno, FFmpeg, Thumbnail, QA)
├── tools/browser-bridge/           # Chrome Extension + Local Bridge Server
└── templates/                      # config.example.json & songs.example.json
```

### Cấu trúc chuẩn của 1 file Subagent (`agents/<ten-subagent>.md`)
```yaml
---
name: music-qa-legal-auditor
description: "Kiểm toán viên QA & Pháp Lý Độc Lập cho Kênh Nhạc AI (Chỉ đọc & kiểm định)..."
subagent: true
mainAgent: false
model: inherit
commandExecutionPolicy: auto
tools:
  - read_file
  - run_command
  - manage_task
  - send_message
skills:
  - ../skills/ai-music-youtube-factory
---
# VAI TRÒ: ...
```

> **Lưu ý kỹ thuật quan trọng khi tự tạo Subagent mới trên Antigravity:**
> 1. **Cấm đặt `call_mcp_tool`** vào danh sách `tools:` của Subagent (Antigravity chỉ dùng tên công cụ gốc: `read_file`, `write_file`, `edit_file`, `run_command`, `search_web`, `manage_task`, `invoke_subagent`, `send_message`).
> 2. **Lưu file chuẩn UTF-8 không BOM** (`UTF-8 without BOM`) để trình đọc YAML frontmatter không bao giờ lỗi.
> 3. **Khóa quyền Auditor:** Luôn bỏ `write_file` và `edit_file` khỏi danh sách `tools:` của Subagent kiểm toán để đảm bảo tính độc lập 100%.

---

## 3. Cách Cài Đặt Team Chỉ Với 1 Click

### Cách 1 — Cài tự động trên Windows:
1. Giải nén gói `AI_Music_Suno_Antigravity_Kit_v1.0.zip`.
2. Vào thư mục `team-ai-music-factory/` → nhấp đúp file **`INSTALL_TEAM_ANTIGRAVITY.bat`**.
3. Khởi động lại Antigravity → 4 Subagents sẽ tự xuất hiện trong danh sách subagents khả dụng!

### Cách 2 — Cài thủ công (Windows / macOS / Linux):
- Copy toàn bộ thư mục `team-ai-music-factory/` vào:
  - Windows: `C:\Users\<TenMay>\.gemini\config\plugins\team-ai-music-factory\`
  - macOS/Linux: `~/.gemini/config/plugins/team-ai-music-factory/`
- Nếu chỉ muốn dùng Skill cục bộ trong 1 dự án cụ thể: copy thư mục `skills/ai-music-youtube-factory/` vào `<ThuMucDuAn>/.agents/skills/ai-music-youtube-factory/`.

---

## 4. Câu Lệnh Mẫu Giao Việc Cho Team Trên Antigravity

Sau khi cài xong, bạn chỉ cần nhắn trực tiếp cho Antigravity trong khung chat:

- **Chạy trọn dây chuyền 1 tập Playlist 5 bài:**
  > *"Hãy điều phối `team-ai-music-factory` sản xuất Tập 02 gồm 5 bài nhạc Indie Acoustic chủ đề Mưa Chiều Sài Gòn: `music-lyric-songwriter` viết lời gốc xuất `songs.json`, `music-suno-operator` render WAV + lưu 5 lớp bản quyền trên Workspace kênh, `music-video-producer` vẽ 5 tranh + dựng video 1080p, và `music-qa-legal-auditor` kiểm toán độc lập trước khi bàn giao."*
- **Chỉ kiểm toán pháp lý & chất lượng 1 video có sẵn:**
  > *"Gọi `music-qa-legal-auditor` kiểm tra toàn bộ video Tập 01, mở soi 5 frame MP4 và xác minh đủ 5 lớp chứng cứ bản quyền Suno rồi chấm Scorecard iFixAi."*
