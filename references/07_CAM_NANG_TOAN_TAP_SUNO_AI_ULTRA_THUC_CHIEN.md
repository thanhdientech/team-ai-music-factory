# CẨM NANG TOÀN TẬP KHÓA HỌC SUNO AI ULTRA — DP MUSIC ACADEMY (`dpacademy.vn`)

> **Phạm vi tổng hợp:** Toàn bộ giáo trình tài khoản **ULTRA CAO CẤP (75 bài học / 8 gói khóa & quà tặng)** gồm **21 bài khóa chính ULTRA**, **17 bài AI Music Fast-Track**, **Quà tặng "3 Bước Khử Mùi AI"**, **12 Module Nhạc Lý Cơ Bản (`MT-101`)**, **13 Module Nhạc Lý Nâng Cao (`MT-201`)**, và **200 Vòng Hòa Thanh Tạo Hit V-Pop** (100 Trung cấp + 100 Cao cấp).
> - **Lưu ý khắc phục lỗi không xem được video trên web (`dpacademy.vn/huong-dan/video-loi-mang`):** Đổi DNS sang Google (`8.8.8.8` / `8.8.4.4`, `dns.google`) hoặc Cloudflare (`1.1.1.1`).

---

## PHẦN 1 — CÀI PHẦN MỀM NÀO · REPO GITHUB NÀO · TÀI KHOẢN NÀO · LƯU Ý GÌ?

### 1.1. Bảng Phần Mềm & Plugin Cần Cài Đặt (Kèm Repo / Link Tải Chính Thức)

| # | Phần mềm / Plugin | Vai trò trong quy trình | Repo GitHub / Link tải chính thức | Chi phí | Lưu ý cài đặt bắt buộc |
|---|---|---|---|---|---|
| **1** | **UVR5 (Ultimate Vocal Remover GUI v5.6.0)** | Tách Stem 2 Pass: Pass 1 tách Vocal/Beat (`MDX-Net`), Pass 2 tách đa nhạc cụ (`Demucs`) | Repo GitHub: `https://github.com/Anjok07/ultimatevocalremovergui/releases/tag/v5.6.0` | **Miễn phí (Open Source)** | **BẮT BUỘC cài trên ổ đĩa chính `C:\`** (tránh lỗi path/CUDA). Máy dùng GPU AMD hoặc Intel Arc chọn bản **DirectML**; máy NVIDIA ưu tiên bản CUDA / Beta Roformer. |
| **2** | **REAPER (DAW)** | Cắt ghép, căn nhịp BPM, phối lại beat-vocal, gắn FX khử mùi AI, xuất WAV/MP3 chuẩn | `https://www.reaper.fm/download.php` | Dùng thử đầy đủ / Bản quyền cá nhân rẻ | Vào `Preferences -> Audio -> Device`: chọn **`WASAPI`**, **`Shared mode`**, **`Block size: 512 samples`**, Input/Output `2 channels`, tick `Enable`. |
| **3** | **TDR Nova (VST3)** | **Bước 1 Khử Mùi AI** — Dynamic EQ cắt dải thừa (`HP ~30Hz`, `LP ~16-18kHz`) và đè dải đục/chói kiểu AI | `https://www.tokyodawn.net/tdr-nova/` | **Miễn phí** | Giải nén cài file `.vst3` vào thư mục VST3 chuẩn (`C:\Program Files\Common Files\VST3\`) rồi Re-scan trong REAPER. |
| **4** | **TDR Kotelnikov (VST3)** | **Bước 2 Khử Mùi AI** — Mastering Compressor làm "keo dính" (glue) bản phối mượt mà | `https://www.tokyodawn.net/tdr-kotelnikov/` | **Miễn phí** | Gắn trên track **`Master`** sau TDR Nova; nén nhẹ tay để giữ độ động (dynamic range). |
| **5** | **LoudMax (VST3)** | **Bước 2/3 Khử Mùi AI** — Look-Ahead Brickwall Limiter nâng độ lớn sạch, chặn vỡ tiếng | `https://loudmax.blogspot.com/` *(hoặc `https://splice.com/plugins/24164-loudmax-vst-au-by-thomas-mundt`)* | **Miễn phí** | Khóa trần đầu ra (**Out / Ceiling**) ở **`-1.0 dB`** để chống méo True Peak khi nén lên YouTube/Spotify. |
| **6** | **Youlean Loudness Meter 2 (VST3)** | **Bước 3 Khử Mùi AI** — Đồng hồ đo chuẩn độ lớn LUFS & True Peak trước khi xuất file | `https://youlean.co/youlean-loudness-meter/` | **Miễn phí** | Gắn **CUỐI CÙNG** trên chuỗi FX của **`Master`**; kiểm tra **`Integrated LUFS`** đạt khoảng **`-12` đến `-14 LUFS`** và **`True Peak Max <= -1.0 dB`**. |
| **7** | **MuseScore** *(Module 4 ULTRA)* | Soạn/ký âm giai điệu MIDI sạch làm nguồn đầu vào hợp pháp | `https://musescore.org/` | **Miễn phí (Open Source)** | Dùng để vẽ giai điệu gốc khi tự sáng tác hoặc tạo file MIDI/Audio đưa vào REAPER / Suno. |
| **8** | **Waves VST3 Bundle** *(Tùy chọn nâng cao trong Bài 11)* | Bộ plugin mix chuyên sâu (`CLA Vocals`, `L1 Limiter`, `C1 Comp`, `DeEsser`, `H-Delay`, `Q10`, `Renaissance Bass`, `SoundShifter Pitch`) | `https://www.waves.com/` | Trả phí (tùy chọn) | Không bắt buộc với người mới — hoàn toàn có thể thay thế bằng bộ 4 VST miễn phí (mục 3–6) + FX gốc của REAPER. |

### 1.2. Bảng Tài Khoản & Nền Tảng Web Cần Chuẩn Bị

| # | Nền tảng / Tài khoản | Mục đích sử dụng | Gói khuyến nghị & Chi phí | Lưu ý sống còn |
|---|---|---|---|---|
| **1** | **Suno AI** (`https://suno.com/`) | Tạo nhạc AI có lời / không lời, Persona, Song Editor, Cover từ audio tham chiếu | **Pro (`$10/tháng`, `$8/tháng` theo năm):** 2,500 credits (~500 bài), quyền thương mại, tạo 10 bài song song.<br>**Premier (`$30/tháng`, `$24/tháng` theo năm):** 10,000 credits (~2,000 bài). | **TUYỆT ĐỐI dùng gói trả phí** nếu khai thác thương mại; phải tải bằng **lượt Download hợp lệ** của gói (quay màn hình / rip stream KHÔNG có quyền thương mại theo Suno ToS). |
| **2** | **Google Gemini** (`https://gemini.google.com/`) hoặc **ChatGPT** | Chuẩn hóa ý tưởng tiếng Việt thành 5–7 thành phần Prompt tiếng Anh + viết/sửa lời có vần điệu | Miễn phí hoặc Plus/Pro | Dùng vai trò *"Chuyên gia viết prompt Suno AI"* để dịch ý tưởng sang thuật ngữ nhạc lý tiếng Anh chuẩn. |
| **3** | **BandLab Mastering** (`https://www.bandlab.com/mastering`) | Master AI nhanh trực tuyến với 4 preset `Universal`, `Fire`, `Clarity`, `Tape` | Miễn phí (tài khoản BandLab) | Luôn bấm nút chuyển **Original / Mastered** để nghe so sánh; tránh lạm dụng nếu bài đã Master tay trên REAPER. |

### 1.3. Quy Tắc Tổ Chức Thư Mục Làm Việc (Bài 02 & Bài 05)

Mỗi bài hát/dự án cần tạo cấu trúc thư mục tách bạch ngay từ đầu để dễ quản lý phiên bản & làm hồ sơ chứng minh nguồn gốc (bằng chứng sáng tạo khi cần):
```text
Ten_Du_An_Bai_Hat/
├── 01_Prompt_Lyrics/        # Lưu lời gốc, bản nháp có dấu thời gian, prompt Suno
├── 02_Suno_Demo_Raw/        # Lưu các bản tạo thử từ Suno (đặt tên v1, v2, best...)
├── 03_UVR5_Stems/           # Pass1_MDX (Vocals/Instrumental) & Pass2_Demucs (Drums/Bass/Other)
├── 04_Reaper_Project/       # File dự án .RPP (bằng chứng chỉnh sửa của con người)
└── 05_Final_Master/         # File WAV 24-bit gốc + MP3 320kbps + ảnh chụp điều khoản Suno
```

---

## PHẦN 2 — HƯỚNG DẪN TỪNG BƯỚC CÓ ẢNH MINH HỌA CHO TỪNG TRƯỜNG HỢP & TỪNG LOẠI NHẠC

---

### TRƯỜNG HỢP 1: SÁNG TÁC NHẠC CÓ LỜI (VOCAL) — TỪ Ý TƯỞNG ĐẾN BẢN DEMO HOÀN CHỈNH (BÀI 01–05)

#### Bước 1.1: Dùng Gemini / ChatGPT chuẩn hóa ý tưởng thành Prompt chuẩn (Bài 03)
Thay vì gõ vu vơ *"nhạc buồn hay"*, gửi câu lệnh đóng vai sau vào **Google Gemini**:
> *"Bạn là một chuyên gia viết prompt cho Suno AI. Tôi sẽ mô tả ý tưởng bài hát của tôi bằng ngôn ngữ tự nhiên, hãy giúp tôi viết lại thành một prompt hoàn chỉnh, đúng chuẩn để đưa vào Suno, theo cấu trúc: (1) Thể loại nhạc, (2) Mood/cảm xúc, (3) Nhạc cụ chủ đạo, (4) Tempo (nhanh/chậm/vừa + BPM ước lượng), (5) Giọng hát mong muốn (nếu bài có lời)."*

- **Ví dụ thực chiến trong bài học:** Chủ đề người con đi làm xa nhớ mẹ ở quê → `Ballad`, `Sâu lắng`, `sáo trúc, đàn ca đương đại Việt Nam`, `Tempo: 65 BPM`, `Nam trung, ấm áp` → Gemini xuất Style Prompt tiếng Anh:
  `vietnamese contemporary folk ballad, melancholic, nostalgic, emotional, warm male baritone vocals, solo bamboo flute lead, soft acoustic guitar, 65 bpm, Cm`

#### Bước 1.2: Nhập Custom Mode trên Suno AI (Bài 03 & Bài 04)
1. Vào `Create` → bật **Custom / Advanced Mode**, chọn đúng **Workspace** theo kênh/dự án và phiên bản model mới nhất.
2. Dán lời bài hát vào ô **Lyrics** có gắn rõ **Structure Metatags** kiểm soát cao trào: `[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus - Emotional/Dynamic]`, `[Bridge]`, `[Outro - Slowing Down, Soft Fade Out]`.
3. Dán Style Prompt tiếng Anh vào ô **Styles**, và dùng ô **Exclude Styles** (Negative Prompting) để chặn yếu tố không mong muốn (vd: `auto-tune, EDM drop, screaming vocals`).

#### Bước 1.3: Khóa Giọng Ca Sĩ Bằng **Persona** & Chỉnh Sửa Từng Đoạn Bằng **Song Editor** (Bài 04)
- **3 Bước Tạo & Dùng Persona chuẩn:**
  1. Chọn **1 bài hát có đoạn hát chính rõ ràng, không lẫn nhiều bè**.
  2. Lưu thành **Persona** — **nhớ chọn đúng giới tính giọng hát**.
  3. Áp dụng lại Persona này cho các bài mới, đổi thể loại/mood tự do mà vẫn giữ nhất quán 1 "ca sĩ ảo" cho cả kênh.
- **Chỉnh lỗi cục bộ (Replace Section):** Mở **Suno Song Editor** (`Edit`), quét đúng đoạn hát bị ngọng/vỡ nhịp và bấm `Replace` để tạo lại riêng đoạn đó mà không phải bỏ cả bài.

---

### TRƯỜNG HỢP 2: SÁNG TÁC NHẠC KHÔNG LỜI (INSTRUMENTAL) — CÔNG THỨC 5 TẦNG, NHẠC THIỀN & BOSSA NOVA (BÀI 06–08)

#### 2.1. Công Thức Style Prompt 5 Tầng (Bài 06 — Tài liệu gốc [`ultra_06`](./02-cong-thuc-prompt-5-tang-thien-bossanova-va-persona.md))

```text
Prompt = [1. Thể loại] + [2. Nhạc cụ chủ đạo Lead/Rhythm] + [3. Tempo & Tông nhạc] + [4. Màu sắc & Không gian] + [5. Chất lượng Mix/Master]
```

| Tầng | Mục tiêu | Từ khóa mẫu chuẩn |
|---|---|---|
| **1. Genre & Style** | Định hình gu ngay từ đầu | `Bossa Nova`, `Lofi Hip Hop`, `Ambient Meditation`, `Cinematic Orchestral`, `Smooth Jazz` |
| **2. Lead & Rhythm Instruments** | Phân vai nhạc cụ giai điệu & nhạc cụ nền | `Warm nylon acoustic guitar lead`, `grand piano chord progression`, `upright acoustic bass`, `soft brush drums` |
| **3. Tempo & Key** | Giữ khung nhịp & điệu tính mạch lạc | `65 BPM`, `slow tempo`, `A minor key`, `4/4 swing rhythm` |
| **4. Mood & Atmosphere** | Cảm xúc và chiều sâu không gian vang | `Nostalgic`, `relaxing coffee shop vibe`, `lush Reverb space`, `warm tape saturation`, `calm` |
| **5. Production Quality** | Quyết định bản nhạc nghe "đắt" chuẩn phòng thu | `Clean studio recording`, `wide stereo image`, `audiophile quality`, `mastered` |

- **Kỹ thuật Ép AI Đánh Solo Nhạc Cụ (dán Meta-tags vào ô Lyrics khi làm hòa tấu):**
  ```text
  [Intro - Soft Nylon Guitar Solo, 75 BPM]
  [Part A - Piano and Upright Bass Enter]
  [Part B - Full Bossa Nova Drum Beat, Guitar Lead]
  [Solo - Virtuoso Jazz Piano Solo, 8 bars]
  [Bridge - Soft Flute and Nylon Guitar Duet]
  [Outro - Nylon Guitar Solo Slowing Down, Fade Out]
  ```

#### 2.2. 5 Trường Phái Nhạc Thiền / Relax & 8 Prompt Mẫu Sẵn Dùng (Bài 07 — [`ultra_07`](./02-cong-thuc-prompt-5-tang-thien-bossanova-va-persona.md))

> **Quy tắc bắt buộc khi tạo nhạc thiền trên Suno:** Bật `Custom Mode = ON`, bật `Instrumental = ON`, dán thẻ `[Instrumental]` + cấu trúc vào Lyrics, và **LUÔN giữ cụm khóa âm ở cuối Style**: `no drums, no beat, no percussion`.

| Trường phái | Mẫu | Style Prompt chuẩn copy thẳng vào Suno |
|---|---|---|
| **1. Sound Bath & Solfeggio** | **1A — Chuông Pha Lê** | `ambient sound bath, solfeggio frequency style, crystal singing bowls, warm analog synth pad drone, lush long reverb, spatial audio, ultra slow tempo, 40 bpm, peaceful, tranquil, floating, no drums, no beat, no percussion, no bass drop` |
| **1. Sound Bath & Solfeggio** | **1B — Chuông Xoay Tây Tạng 432Hz** | `tibetan singing bowls resonance, 432Hz solfeggio ambient vibe, deep metallic harmonics, continuous warm drone background, spatial soundscape, slow evolving texture, meditative, serene, ultra slow tempo, no beat, no drums` |
| **2. Thiên Nhiên (Nature)** | **2A — Sông Suối & Guitar Gỗ** | `organic nature ambient, flowing river water soundscape, gentle stream SFX, soft acoustic guitar swells, warm synth pad, subtle wind chimes, lush long reverb, immersive environmental audio, slow motion, peaceful, 42 bpm, no drums, no percussion` |
| **2. Thiên Nhiên (Nature)** | **2B — Mưa Rơi & Piano Tối Giản** | `rain ambient meditation, gentle rainfall soundscape, morning forest birdsong, soft minimal piano, sustained warm pads, serene nature soundscape, spatial audio, 40 bpm, calm, floating, no drums, no beat` |
| **3. Thiền Tông Đông Á** | **3A — Thiền Viện (Sáo, Mõ, Chuông Chùa)** | `zen temple meditation, East Asian traditional ambient, soft bamboo flute solo, gentle temple wooden block rhythm, deep bronze temple bell strike, delicate guzheng plucks, natural acoustics, meditative space, ultra slow tempo, serene, contemplative, no drums, no electronic synths` |
| **3. Thiền Tông Đông Á** | **3B — Cổ Cầm (Guqin) & Mõ Thiền** | `traditional guqin ambient, zen buddhism vibe, subtle temple fish wooden block, soft bamboo wind chimes, spacious reverb, ancient eastern temple audio, slow tempo, peaceful, meditative, pure acoustic instruments, no modern beat, no synth` |
| **4. Mật Tông Tây Tạng** | **4A — Tụng Trầm & Tù Và Dungchen** | `tibetan mantra ambient, deep throat chanting drone, low pitch monk chanting style, dungchen horn swells, singing bowls resonance, tingsha cymbals, mystical esoteric soundscape, spatial audio, slow evolving drone, hypnotic, trance meditation, no drums, no uptempo percussion` |
| **5. New Age Spa Hiện Đại** | **5A — Spa Piano & Cello Pads** | `new age spa meditation, modern zen ambient, minimalist soft piano, warm ethereal synth pads, legato cello swells, spatial acoustic reverb, delicate, elegant, relaxing, stress relief, 45 bpm, no drums, no beat, no heavy bass` |

#### 2.3. 5 Mẫu Prompt Bossa Nova & Hòa Tấu + Extend (Bài 08 — [`ultra_08`](./02-cong-thuc-prompt-5-tang-thien-bossanova-va-persona.md))

> **Lưu ý kỹ thuật Bossa Nova:** Giữ Style Prompt gọn **`<= 120–150 ký tự`** để AI tập trung cao nhất; dùng `Extend` từ đoạn chuyển mượt để kéo dài bài hòa tấu.

1. **Classic Bossa (100 BPM):** `classic bossa nova, Brazilian warmth, nylon-string guitar, soft fingerstyle, breathy female vocal, close-mic, relaxed, 100 BPM`
2. **Jazz Bossa (110 BPM):** `jazz bossa, cool jazz harmony, tenor saxophone solo, warm Rhodes piano, upright bass, brushed drums, smooth male vocal, sophisticated, 110 BPM`
3. **Samba-Bossa (125 BPM):** `samba-bossa, upbeat Brazilian groove, pandeiro percussion, cuica, fast nylon guitar batida, lively, bright, tropical vibe, 125 BPM` *(từ khóa đắt giá: `pandeiro`, `cuica`, `batida`)*
4. **Lo-Fi Bossa (85 BPM):** `lo-fi bossa nova, chillhop, dusty vinyl crackle, warm jazzy chords, soft electric piano, mellow muted trumpet, relaxed urban lounge, 85 BPM`
5. **Bossa Orchestral (88 BPM):** `bossa nova ballad, lush orchestral strings, romantic sweeping violins, gentle acoustic guitar, melancholic, saudade, cinematic mix, 88 BPM` *(từ khóa đắt giá: `saudade`)*

---

### TRƯỜNG HỢP 3: BẢN QUYỀN ÂM NHẠC VIỆT NAM & COVER / PHỐI LẠI HỢP PHÁP (BÀI 09, 11, 12)

> Toàn văn bài giảng 38,343 ký tự cập nhật tháng 09/2026 lưu tại [`./03-ban-quyen-am-nhac-vn-va-cover-phoi-lai-hop-phap.md`](./03-ban-quyen-am-nhac-vn-va-cover-phoi-lai-hop-phap.md).

#### 3.1. Mô Hình 3 Tầng Của Một Bài Hát (Luật SHTT VN sửa đổi 2022 & NĐ 134/2026)

| Tầng | Bản chất tài sản | Chủ sở hữu | Căn cứ pháp lý & Thời hạn |
|---|---|---|---|
| **Tầng 1 — Tác phẩm** | Phần nhạc + phần lời (tồn tại kể cả chưa ai hát) | Nhạc sĩ, người viết lời | **Quyền tác giả** (Điều 19, 20, 27): Quyền nhân thân **vô thời hạn**; Quyền tài sản **suốt đời + 50 năm** (tính đến `24h ngày 31/12`). |
| **Tầng 2 — Cuộc biểu diễn** | Cách thể hiện của ca sĩ/nhạc công | Ca sĩ, nhạc công, nhạc trưởng | **Quyền liên quan** (Điều 29, 34): **50 năm** kể từ năm tiếp theo năm định hình. |
| **Tầng 3 — Bản ghi âm** | File âm thanh định hình trong phòng thu | Người bỏ tiền đầu tư & tổ chức thu (hãng đĩa/NSX) | **Quyền liên quan** (Điều 30, 34): **50 năm** kể từ năm tiếp theo năm công bố/định hình. |

#### 3.2. Sự Thật Pháp Lý Về Nhạc AI (Tách Bạch Hợp Đồng vs Pháp Luật)
- **Mặt Hợp đồng (Suno ToS):** Gói trả phí **Pro/Premier** + **lượt Download hợp lệ** mới cho phép dùng thương mại. Gói Free hoặc **quay màn hình / rip stream KHÔNG có quyền thương mại**.
- **Mặt Pháp luật (USCO 01/2025 & Điều 12a Luật SHTT VN):** AI không phải con người → **prompt đơn thuần KHÔNG tạo quyền tác giả**. Bạn có thể dùng thương mại nhưng rất khó ngăn người khác dùng lại bản thuần AI.
- **Cách bảo vệ mạnh nhất:** Bồi **đóng góp thật của con người** (tự viết lời, tự hát, chơi nhạc cụ thật, cắt ghép/mix trong REAPER) và **lưu toàn bộ bằng chứng có dấu thời gian** (file `.RPP`, bản nháp lời, ảnh chụp Suno ToS tại ngày tạo — bài học thắng kiện từ vụ *"Gánh Mẹ"* 122,4 triệu đồng).
- **CẢNH BÁO ĐỎ (RỦI RO HÌNH SỰ ĐIỀU 225 BLHS):** **TUYỆT ĐỐI KHÔNG đăng ký YouTube Content ID cho nhạc thuần AI** (không có quyền độc quyền). Án lệ khởi tố vụ BH Media ngày `15/5/2026` cho thấy lạm dụng nhận diện tự động quy mô thương mại có thể bị phạt tới **1 tỷ đồng / 3 năm tù (cá nhân)** hoặc **3 tỷ đồng / đình chỉ hoạt động (pháp nhân)**.

#### 3.3. 5 Bước Cover Hợp Pháp & 4 Lý Do Suno Chặn Upload/Lời
- **5 Bước Cover sạch:** (1) Xin phép chủ tác phẩm hoặc qua **VCPMC**; (2) **KHÔNG** lấy beat/bản ghi gốc người khác (tự phối mới hoặc mua beat có giấy phép rõ); (3) **KHÔNG** sửa lời/đổi tên tác phẩm (đụng quyền nhân thân); (4) Ghi đầy đủ credit tác giả; (5) Bị claim đúng thì chấp nhận, chỉ khiếu nại khi có văn bản/bằng chứng thật.
- **4 Nhóm lỗi Suno chặn upload/lời:** (1) Audio khớp DB bản quyền hoặc vượt trần **60 giây (Basic) / 8 phút (Pro-Premier)**; (2) Nhắc **tên nghệ sĩ / thương hiệu** trong prompt → thay bằng mô tả phong cách; (3) Giọng người khác không có đồng ý; (4) Lỗi file/trình duyệt.
- **Lưu ý 7 hiểu lầm phải bỏ:** Ghi credit ≠ được phép dùng; **KHÔNG có luật "dưới 30 giây miễn phí"**; Chưa đăng ký vẫn có quyền tác giả; Phi lợi nhuận vẫn có thể vi phạm; Đóng tiền VCPMC mới xong Tầng 1 (phát bản ghi ở quán cà phê từ `01/7/2026` theo NĐ `134/2026` mức `3,04–13,68 triệu/năm` tại HN/HCM còn phải lưu ý Tầng 3 RIAV).

#### 3.4. Checklist Hồ Sơ Bằng Chứng Pháp Lý Bắt Buộc Phải Lưu Cho Mỗi Bài / Tập Nhạc

Để tự bảo vệ trọn vẹn cả về **Hợp đồng với nền tảng AI** (khi bị YouTube đánh claim / xét duyệt YPP) lẫn **Pháp luật Việt Nam** (khi phát sinh tranh chấp quyền tác giả như bài học vụ *"Gánh Mẹ"*), mỗi bài hát hoặc mỗi tập nhạc cần lưu đủ **3 nhóm bằng chứng** sau trong cùng thư mục dự án:

| Nhóm bằng chứng | Mục đích pháp lý | Các file / tài liệu bắt buộc phải giữ |
|---|---|---|
| **Nhóm 1 — Bằng chứng Hợp đồng AI** *(Suno / Flow Music)* | Chứng minh có quyền thương mại hợp lệ từ gói trả phí tại thời điểm tạo bài | • **Hóa đơn / Biên lai thanh toán** gói Suno Pro/Premier hoặc Google AI Ultra trong tháng tạo bài (PDF / ảnh Billing có ngày + email tài khoản).<br>• **Ảnh chụp Điều khoản dịch vụ (Terms of Service / Commercial Rights)** có hiển thị ngày tháng ngay tại ngày tạo & tải (phòng nền tảng đổi điều khoản về sau).<br>• **URL bài hát chính chủ** trong Workspace của kênh + **JSON metadata gốc** (`raw_clip_metadata.json` có `ownership_reason = "subscribed"`) + **file âm thanh tải hợp lệ** kèm mã băm **`SHA-256`**. |
| **Nhóm 2 — Bằng chứng Đóng góp Con người** *(Có dấu thời gian)* | Chứng minh quyền tác giả thật trên phần lời / giai điệu / hòa âm / hậu kỳ (vì prompt thuần AI không tạo quyền tác giả) | • **Bản nháp lời gốc tự viết/tự sửa có dấu thời gian** (`HUMAN_LYRICS_ORIGINAL.txt`, Google Docs Version History, email tự gửi hoặc bài đăng đặt cọc ngày tháng trước khi phát hành).<br>• **File dự án DAW & Hậu kỳ:** file **REAPER (`.RPP`)** hoặc **CapCut Draft**, bộ stem tách từ UVR5 (`Vocals / Drums / Bass / Other`) và ảnh chụp chuỗi FX (`TDR Nova → Kotelnikov → LoudMax → Youlean`).<br>• **File thu mộc thô (raw audio)** nếu có tự hát, ngân nga giai điệu mẫu (ULTRA TH03) hoặc chơi nhạc cụ thật.<br>• **Nhật ký sáng tạo thật (`HUMAN_CREATIVE_PROOF.md`)** ghi nhận công đoạn tuyển chọn/chỉnh sửa của chủ kênh (cấm ngụy tạo). |
| **Nhóm 3 — Bằng chứng Cover, Hợp tác & Phát hành** | Ngăn rủi ro 3 gậy YouTube & rủi ro hình sự Điều 225 BLHS | • **Nếu Cover:** Văn bản xin phép tác giả / biên lai **VCPMC** + hóa đơn mua beat sạch.<br>• **Nếu làm chung nhiều người:** **Split Sheet** ghi tỷ lệ sở hữu có xác nhận của các bên.<br>• **Nếu bị chặn / claim nhầm:** Chụp **nguyên văn thông báo lỗi**, gom Nhóm 1 + Nhóm 2 gửi khiếu nại có căn cứ (kèm mẫu thư kháng cáo EN).<br>• **Thiết luật phát hành:** Luôn bật khai báo **AI = Có** trong YouTube Studio; **TUYỆT ĐỐI BỎ TÍCH `YouTube Content ID`** trên RouteNote/DistroKid cho nhạc AI. |

- **Cấu trúc thư mục lưu trữ chuẩn 5 ngăn cho mỗi bài/tập:**
```text
Ten_Du_An_Bai_Hat/
├── 01_Prompt_Lyrics/        # Bản nháp lời có dấu thời gian + HUMAN_CREATIVE_PROOF.md + Prompt Suno
├── 02_Suno_Demo_Raw/        # File audio tải hợp lệ + ảnh chụp trang bài hát + JSON metadata + SHA-256
├── 03_UVR5_Stems/           # Stems tách Pass 1 (MDX-Net) & Pass 2 (Demucs)
├── 04_Reaper_Project/       # File .RPP (bằng chứng con người mix/cắt ghép) + file thu mộc (nếu có)
└── 05_Phap_Ly_Final/        # Hóa đơn Suno/Ultra + ảnh chụp ToS ngày tạo + WAV 24-bit/MP3 320k + thư kháng cáo EN
```
- **Phân việc tự động vs lưu tay trên hệ thống Team 17:** Bộ công cụ `suno_vocal_batch.py` + `init_human_proof.py` đã tự động lưu sẵn **JSON metadata, mã `SHA-256`, `HUMAN_LYRICS_ORIGINAL.txt`, `HUMAN_CREATIVE_PROOF.md` và thư kháng cáo EN**. Chủ kênh chỉ cần bổ sung tay 3 mục: **(1) Hóa đơn gói tháng đó**, **(2) Ảnh chụp trang ToS ngày tạo**, và **(3) File `.RPP` của REAPER / file thu mộc (nếu có)**.

---

#### 3.5. Tóm Tắt Ngưỡng Rủi Ro Hình Sự (Điều 225 Bộ Luật Hình Sự VN)
- **3 ngưỡng kích hoạt hình sự:** Xâm phạm quyền tác giả/quyền liên quan **với quy mô thương mại**, HOẶC **thu lợi bất chính >= 50 triệu đồng** (tăng nặng >= 300 triệu), HOẶC **gây thiệt hại >= 100 triệu đồng** (tăng nặng >= 500 triệu).
- **Khung phạt:** Cá nhân 50–300 triệu / cải tạo đến 3 năm (tăng nặng 300 triệu–1 tỷ hoặc **phạt tù 6 tháng–3 năm**); Pháp nhân 300 triệu–1 tỷ (tăng nặng 1–3 tỷ hoặc **đình chỉ hoạt động 6 tháng–2 năm**).
- **3 bẫy nhạc AI phải tránh tuyệt đối:** (1) Bật YouTube Content ID cho nhạc thuần AI (không có quyền độc quyền, nhận diện sai diện rộng — án lệ vụ BH Media 15/5/2026); (2) Lấy beat/bản ghi có bản quyền nạp Suno Remix/Cover thương mại không xin phép; (3) Đứng tên độc quyền lời thơ/giọng hát của người khác.

---

### TRƯỜNG HỢP 4: HẬU KỲ CHUYÊN NGHIỆP — SETUP REAPER → TÁCH STEM UVR5 2-PASS → "3 BƯỚC KHỬ MÙI AI" → MASTERING (BÀI 10–15 + QUÀ TẶNG 2)

#### Bước 4.1: Cài Đặt REAPER & Template 4 Track Chuẩn (Bài 10 & Bài 11)
1. Mở REAPER → `Options -> Preferences -> Audio -> Device`:
   - `Audio system`: **WASAPI (Windows 7/8/10/11/Vista)**
   - `Mode`: **Shared mode** · `Block size`: **512 samples** · `Input/Output channels`: **2** · tick **`Enable`**.
2. Tạo Template gồm 4 track chuẩn: **`Master`** (thanh mixer dưới cùng), Track 1 **`BEAT`**, Track 2 **`Vocal`**, Track 3 **`Vox`** (bè/lớp vocal bổ sung).
3. Nếu phối lại nâng cao (Bài 11): Kéo beat và vocal vào căn khớp lưới nhịp BPM, điều chỉnh fader cân bằng (gain staging), có thể dùng bộ Waves hoặc bộ 4 VST miễn phí dưới đây.

#### Bước 4.2: Tách Stem Siêu Sạch Bằng UVR5 — Quy Trình 2 Pass (Bài 13 — [`ultra_13`](./04-hau-ky-uvr5-2pass-3-buoc-khu-mui-ai-va-mastering.md))

- **PASS 1 — Tách chính Vocal / Instrumental bằng `MDX-Net`:**
  - `Choose Process Method`: **`MDX-Net`**
  - `Model`: **`Kim_Vocal_2`** hoặc **`MDX23C`** *(tải trong `Download Center` của UVR5 — sạch nhất, ít artifacts nhất)*
  - `Segment Size`: **`256`** hoặc **`Auto`**
  - `Overlap`: **`4`** hoặc **`8`** *(giảm giật pha / sột soạt ranh giới khung)*
  - Tick cả **`Save Vocals`** và **`Save Instrumental`** → bấm **`Start Processing`**.
- **PASS 2 — Tách đa nhạc cụ (Drums, Bass, Other) từ file Instrumental bằng `Demucs`:**
  - `Choose Process Method`: **`Demucs`**
  - `Model`: **`htdemucs_ft`** *(fine-tuned tốt nhất cho dải trầm & bộ gõ)*
  - `Stem Selection`: **`All Stems`** *(Vocal, Drums, Bass, Other)*
  - `Shifts`: **`2`** hoặc **`4`** · `Overlap`: **`0.25`** → bấm **`Start Processing`**.

#### Bước 4.3: Cheatsheet "3 Bước Khử Mùi AI" Bằng 4 VST3 Miễn Phí Trong REAPER (Quà tặng 2)

1. **Bước 1 — Dọn tần số rác & đè cộng hưởng gắt kiểu AI (`TDR Nova` Dynamic EQ trên track `BEAT` và `Master`):**
   - Bật **`HP` (High-Pass Filter)** cắt gọn siêu trầm thừa dưới **`~30 Hz`** và **`LP` (Low-Pass Filter)** làm dịu dải siêu cao chói gắt trên **`~16–18 kHz`** *(nơi AI hay sinh tiếng xì kim loại / sạn cao tần)*.
   - Dùng các band Dynamic EQ (`Band I–IV`) nhấn nhẹ các vùng mid-low đục (`200–400 Hz`) và vùng gắt (`2–5 kHz`) để nhường chỗ cho Vocal.
2. **Bước 2 — Làm mượt kết dính & nâng độ lớn an toàn (`TDR Kotelnikov` → `LoudMax` trên track `Master`):**
   - Gắn **`VST3: TDR Kotelnikov`** để nén kết dính nhẹ nhàng (glue) giúp beat và vocal hòa quyện như thu chung 1 phòng.
   - Gắn **`VST3: LoudMax`** kéo ngưỡng **`Thresh`** xuống vừa đủ độ lớn mục tiêu, và **khóa trần `Output / Ceiling` ở `-1.0 dB`**.
3. **Bước 3 — Kiểm chuẩn LUFS & True Peak (`Youlean Loudness Meter 2` đặt cuối cùng trên `Master`):**
   - Nghe cả đoạn cao trào (Chorus) và đối chiếu đồng hồ Youlean:
     - **`Integrated LUFS`:** lý tưởng quanh **`-12` đến `-14 LUFS`** *(trong video mẫu đạt `-12.2 LUFS` Integrated, `-11.6 LUFS` Short Term, `10.7 LU` Loudness Range)*.
     - **`True Peak Max`:** bắt buộc **`<= -1.0 dB`** để khi đăng YouTube/Spotify không bị nền tảng ép méo tiếng.

#### Bước 4.4: Master AI Nhanh Bằng BandLab Mastering (Bài 14) & Xuất File Chuẩn Trên REAPER (Bài 15 / TH02)
- **Master AI nhanh (khi không muốn tự chỉnh chuỗi Master):** Tải bản mix sạch lên `https://www.bandlab.com/mastering`, thử 4 preset (**`Universal`**, **`Fire`** — tăng lực & độ sáng rõ, **`Clarity`**, **`Tape`**), bấm A/B **`Original / Mastered`** để chọn bản hay nhất rồi Export.
- **Xuất file thành phẩm trên REAPER (`File -> Render`):**
  - `Source`: **`Master mix`** · `Bounds`: **`Entire project`**
  - `Sample rate`: **`44100 Hz`** *(hoặc `48000 Hz` khi làm video YouTube)* · `Channels`: **`Stereo`**
  - Xuất **WAV 24-bit** để lưu master gốc/phân phối, hoặc **`MP3 (encoder by LAME)` · `Constant bitrate (CBR)` · `320 kbps`** để gửi nghe nhanh.

---

### TRƯỜNG HỢP 5: KỸ THUẬT ULTRA CAO CẤP — HÁT THEO GIAI ĐIỆU BẤT KỲ & KIẾM CREDIT (MODULE 2 & 3)

#### 5.1. Thực Hành ULTRA 01 & 02 (Phối MIDI Piano / Căn Nhịp REAPER)
Kết hợp track MIDI Piano (soạn giai điệu hoặc hợp âm gốc trong REAPER/MuseScore) cùng track audio tham chiếu để tạo bản nền hoàn toàn sạch bản quyền trước khi đưa vào Suno.

#### 5.2. ULTRA TH03 [MỚI]: Từ Lời Bài Hát Có Sẵn, Ép AI Hát Theo Giai Điệu Bất Kỳ
1. Chuẩn bị 1 file âm thanh chứa **giai điệu chuẩn** (tự ngân nga/hát mộc, chơi piano/MIDI, hoặc file giai điệu nguồn hợp pháp dưới 8 phút với gói Pro/Premier).
2. Trong Suno `Create`, chọn tab **`Cover`** → bấm **`+ Audio`** tải file giai điệu lên.
3. Dán **lời bài hát mới** (có đầy đủ `[Intro]`, `[Verse]`, `[Chorus]`) vào ô `Lyrics`, nhập phong cách phối khí mới vào `Styles` + `Exclude Styles`.
4. Tinh chỉnh 3 thanh trượt kiểm soát độ bám giai điệu: **`Audio Influence`** (tăng cao để AI bám sát giai điệu gốc), **`Style Influence`**, và **`Weirdness`** → bấm **`Create`** để AI hát đúng lời mới trên nền giai điệu đã nạp!

#### 5.3. Mẹo Kiếm Thêm Credit Miễn Phí Trên Suno (Module 3.2)
Khi Suno bật popup khảo sát **"Đoạn âm thanh nào hay hơn?"**, nghe đủ 20 giây **`Đoạn A`** và **`Đoạn B`** rồi chọn đoạn hay hơn (hoặc *Không thích cả hai*) để nhận thưởng thêm credit tạo nhạc miễn phí.

---

### TRƯỜNG HỢP 6: NHẠC LÝ ỨNG DỤNG (25 MODULE) & THƯ VIỆN 200 VÒNG HÒA THANH TẠO HIT V-POP

#### 6.1. Công Thức Prompt Engineering Nâng Cao 7 Thành Phần (`MT-201 Module 12`)
Mở rộng công thức 6 thành phần cơ bản (`Thể loại · Cảm xúc · Thông số nhạc lý · Nhạc cụ · Giọng hát · Chất lượng sản xuất`) bằng **Thành phần thứ 7 — Kỹ thuật Nhạc lý Nâng cao**:

| Module MT-201 | Kỹ thuật nhạc lý | Từ khóa Suno AI hiểu chính xác |
|---|---|---|
| **M1 Modes** | 7 sắc thái gam | `dorian mode, mixolydian, lydian, phrygian` |
| **M2 Hợp âm mở rộng** | 9, 11, 13 & Alterations | `maj9 chords, m11 voicings, altered dominant (♭9/♯9/♯11)` |
| **M3 Hợp âm mượn** | Secondary Dominant, Tritone Sub | `borrowed chords, secondary dominant, tritone substitution reharm` |
| **M4 Giai điệu & Hook** | Cao trào & đường nét | `catchy repetitive hook, soaring melodic climax` |
| **M5 Prosody** | Khớp lời với thanh điệu | `natural tonal phrasing, title-drop hook` |
| **M6 Chuyển giọng** | Modulation lên tông cuối bài | `key change for final chorus, modulate up a half step` |
| **M7 Voice Leading** | Hòa thanh 4 bè | `SATB choir arrangement, classical voice leading` |
| **M8 Đối vị** | Counterpoint | `contrapuntal texture, interweaving counter-melody` |
| **M9 Jazz Reharm** | Đổi hòa âm Jazz | `jazz reharmonization, upper structure voicings, ii-V-I` |
| **M10 Rhythm nâng cao** | Nhịp lẻ & đa tiết tấu | `7/8 time signature, polyrhythmic percussion` |
| **M11 Phối khí dải tần** | Mật độ & trị Masking | `sparse verse with only bass and vocal, full arrangement in final chorus with strings and brass` |

- **Tư duy "Viết cho Mix" (Module 11):** Mô hình 4 dải tần (**Nền** `40–250Hz` · **Hòa âm** `250–800Hz` · **Giai điệu/Vocal** `800Hz–4kHz` · **Không khí** `4kHz+`). Vocal (`E3–E5`) và Guitar trùng dải tần mạnh nhất → giải quyết **Masking** bằng 3 cách trước khi dùng EQ: **Tách Register (quãng 8)** · **Tách Tiết tấu (phách mạnh/yếu)** · **Tách Không gian (Panning trái–phải)**.

#### 6.2. Thư Viện 200 Vòng Hòa Thanh Tạo Hit V-Pop (5 Thể Loại × 2 Cấp Độ)

Toàn bộ 200 vòng hòa thanh đã tải về đầy đủ dưới dạng Markdown dễ tra cứu & nạp thẳng vào prompt Suno (`chord progression ...`):
- **100 Vòng Trung Cấp:** [Ballad (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [Bolero (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [Jazz (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [R&B (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [Rock (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md)
- **100 Vòng Cao Cấp:** [Ballad (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [Bolero (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [Jazz (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [R&B (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md) · [Rock (20)](./06-thu-vien-200-vong-hoa-thanh-tao-hit-vpop.md)

---

## PHẦN 3 — KẾT QUẢ ĐẠT ĐƯỢC SAU KHI ÁP DỤNG TRỌN BỘ QUY TRÌNH

1. **Làm chủ hoàn toàn 5 dòng sản phẩm âm nhạc AI:** Nhạc có lời đồng nhất giọng ca sĩ (Persona), Nhạc không lời 5 tầng sâu phòng thu, Nhạc Thiền/Spa 5 trường phái không bị nhảy trống, Bossa Nova/Hòa tấu chuẩn nhạc cụ gốc, và Kỹ thuật ULTRA TH03 ép AI hát lời mới theo giai điệu bất kỳ.
2. **Chất lượng âm thanh sạch "mùi AI" đạt chuẩn phát hành số:** Tách riêng Vocal/Drums/Bass/Other bằng **UVR5 2-Pass**, xử lý **3 Bước Khử Mùi AI** (`TDR Nova` → `TDR Kotelnikov` → `LoudMax -1.0 dB` → `Youlean -12/-14 LUFS`) hoặc **BandLab Mastering**, xuất file `WAV 24-bit` / `MP3 320 kbps` sắc nét, không chói kim loại.
3. **An toàn pháp lý tuyệt đối tại Việt Nam (cập nhật 09/2026):** Hiểu rõ 3 tầng bản quyền, tránh sập kênh YouTube (3 gậy) & tránh rủi ro hình sự Điều 225 BLHS khi tuyệt đối không đăng ký Content ID cho nhạc thuần AI; luôn lưu đủ hồ sơ chứng minh đóng góp con người (file `.RPP`, bản nháp, ảnh chụp ToS).
4. **Chuyển hóa thành Tri thức cho AI Agent:** Toàn bộ quy trình, công thức 5–7 tầng, 200 vòng hòa thanh, bộ thông số UVR5/REAPER/VST đã được đóng gói thành Skill chuẩn Antigravity (`suno-ai-music-production-ultra`) để mọi Agent tự động áp dụng ngay khi sản xuất nhạc.
