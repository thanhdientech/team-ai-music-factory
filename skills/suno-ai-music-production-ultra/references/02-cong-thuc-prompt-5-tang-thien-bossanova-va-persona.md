# Công Thức Prompt Suno AI (Có Lời, Không Lời 5 Tầng, Nhạc Thiền, Bossa Nova, Persona & Cover TH03)

## Quy Trình Gemini 5 Trường Chuẩn Hóa Prompt Nhạc Có Lời (Vocal Prompting with Gemini)

Dùng câu lệnh đóng vai trên Google Gemini / ChatGPT để tách mọi ý tưởng bài hát thành 5 trường chuẩn rồi dịch sang từ khóa tiếng Anh cho Suno:
1. **Thể loại nhạc** (`Genre`)
2. **Mood / cảm xúc** (`Mood`)
3. **Nhạc cụ chủ đạo** (`Lead & Rhythm Instruments`)
4. **Tempo** (nhanh/chậm/vừa + ước lượng `BPM`)
5. **Giọng hát mong muốn** (nếu bài có lời: giới tính, âm vực, sắc thái)

- **Ví dụ mẫu thực chiến:** `vietnamese contemporary folk ballad, melancholic, nostalgic, emotional, warm male baritone vocals, solo bamboo flute lead, soft acoustic guitar, 65 bpm, Cm`
- Luôn dùng **Custom / Advanced Mode**, gắn section metatags (`[Chorus - Emotional/Dynamic]`, `[Outro - Slowing Down, Soft Fade Out]`), và điền **`Exclude Styles`** chặn chất âm không mong muốn (`auto-tune, EDM drop, screaming vocals`).

## Quy Trình 3 Bước Tạo Persona & Chỉnh Lỗi Bằng Song Editor (Suno Persona & Section Replace)

1. Chọn **1 bài có đoạn hát chính rõ ràng, không lẫn nhiều bè**.
2. Lưu thành **Persona** — **nhớ chọn đúng giới tính giọng hát**.
3. Áp dụng lại Persona cho các bài mới, đổi thể loại/mood tự do mà vẫn giữ 1 giọng ca sĩ nhất quán.
- Khi 1 câu bị lỗi phát âm/vỡ nhịp: mở **Suno Song Editor** (`Edit`), chọn vùng lỗi và bấm **`Replace`** thay vì bỏ cả bài.

## Kỹ Thuật ULTRA TH03 — Từ Lời Có Sẵn, AI Hát Theo Giai Điệu Bất Kỳ (Suno Cover Reference Audio)

1. Chuẩn bị file audio chứa giai điệu mục tiêu (tự hát/ngân nga mộc, chơi MIDI Piano trong REAPER/MuseScore, hoặc nguồn giai điệu hợp pháp `<= 8 phút` với gói Pro/Premier).
2. Vào `Create` → chọn tab **`Cover`** → bấm **`+ Audio`** tải file giai điệu lên.
3. Dán lời bài hát mới vào `Lyrics` (kèm `[Intro]`, `[Verse]`, `[Chorus]`), nhập `Styles` + `Exclude Styles`.
4. Tinh chỉnh 3 thanh trượt **`Audio Influence`** (tăng cao để bám sát giai điệu gốc), **`Style Influence`**, và **`Weirdness`** → bấm **`Create`**.

---

🎧 Tài liệu bổ sung · Nhạc không lời

## Công thức Style Prompt 5 Tầng

Viết prompt như một kỹ sư phối khí đang xếp dải EQ — kiểm soát từ thể loại, nhạc cụ, tiết tấu, đến không gian và chất lượng bản mix, để bản nhạc nghe có chiều sâu phòng thu thật, không bị "phẳng" hay giống nhạc chợ.

### 🧮 Tư duy 5 tầng

      Prompt =
      Thể loại+
      Nhạc cụ chủ đạo+
      Tiết tấu & hợp âm+
      Màu sắc không gian+
      Chất lượng Mix/Master

1

#### Thể loại & Phong cách Genre & Style

Định hình ngay từ đầu bài nhạc thuộc "gu" nào.

            VD
            Bossa Nova
            Lofi Hip Hop
            Ambient Meditation
            Cinematic Orchestral
            Smooth Jazz

2

#### Nhạc cụ chủ đạo Lead & Rhythm Instruments

Cho AI biết nhạc cụ nào đánh giai điệu chính, nhạc cụ nào đánh nền.

            VD
            Warm nylon acoustic guitar lead
            grand piano chord progression
            upright acoustic bass
            soft brush drums

3

#### Nhịp độ & Tông nhạc Tempo & Key

Khung nhịp và điệu tính giữ cho bản nhạc mạch lạc.

            VD
            65 BPM
            slow tempo
            A minor key
            4/4 swing rhythm

4

#### Màu sắc & Không gian âm thanh Mood & Atmosphere

Cảm xúc và không gian vang tạo chiều sâu cho bản mix.

            VD
            Nostalgic
            relaxing coffee shop vibe
            lush Reverb space
            warm tape saturation
            calm

5

#### Chất lượng xử lý kỹ thuật Production Quality

Lớp cuối quyết định bản nhạc nghe "đắt" hay rẻ tiền.

            VD
            Clean studio recording
            wide stereo image
            audiophile quality
            mastered

### 📚 Thư viện prompt mẫu

          01

#### Nhạc Thiền / Spa / Tĩnh tâm

          Meditation & Healing Music

55 BPMC major

Ambient meditation instrumental, 55 BPM, C major, 432Hz tuning vibe, Tibetan singing bowls, soft bamboo flute melody, deep warm synth pad, atmospheric Reverb, peaceful, serene, sound therapy, clean mix


          02

#### Bossa Nova Cà phê / Quán Chill

          Coffee Bossa Nova

75 BPM

Smooth Bossa Nova instrumental, 75 BPM, warm nylon string guitar fingerpicking, classic jazz grand piano, soft brush snare drum rhythm, upright bass, romantic café atmosphere, nostalgic, stereo panorama


          03

#### Lofi Study / Chillhop

          Học tập & Thư giãn

70 BPM

Lofi hip hop instrumental beat, 70 BPM, dusty vinyl crackle sound, mellow Fender Rhodes piano, muted trumpet fills, warm 808 bass, chill boom bap drums, relaxed vibe, nostalgic


          04

#### Hòa tấu Pop Ballad

          Acoustic Instrumental

68 BPMA minor

Emotional acoustic ballad instrumental, 68 BPM, A minor, solo fingerstyle acoustic guitar, background legato cello, soft piano accompaniment, gentle percussions, cinematic, heartfelt


### 🎛️ Ép AI đánh Solo nhạc cụ

Dù ô Lyrics bị ẩn khi bật Instrumental, bạn vẫn có thể dán các thẻ **Meta-tags** vào ô Lyrics (nếu Suno cho phép hiển thị ô chữ) để phân chia bố cục bài nhạc không lời — mỗi thẻ là một điểm chuyển cảnh cho AI bám theo.

[Intro - Soft Nylon Guitar Solo, 75 BPM]

[Part A - Piano and Upright Bass Enter]

[Part B - Full Bossa Nova Drum Beat, Guitar Lead]

[Solo - Virtuoso Jazz Piano Solo, 8 bars]

[Bridge - Soft Flute and Nylon Guitar Duet]

[Outro - Nylon Guitar Solo Slowing Down, Fade Out]

### ✅ Tổng kết & thực hành

-

        Bật công tắc **Instrumental** để sáng tác nhạc nền / hòa tấu không lời.

-

        Áp dụng **Công thức Prompt 5 Tầng** để kiểm soát từ Thể loại, Nhạc cụ, Tempo đến Không gian Reverb.

-

        Dùng **Meta-tags** phân chia các đoạn Solo nhạc cụ giúp bài nhạc phong phú, không bị lặp lại đơn điệu.

      Thực hành ngay

Mở Suno AI, bật **Instrumental**, chọn một mẫu ở mục Thư viện làm điểm xuất phát, rồi tự viết lại đúng theo Công thức 5 Tầng cho một thể loại khác. So sánh 2 bản: bản theo công thức đủ 5 tầng sẽ nghe có chiều sâu và "đắt" hơn hẳn bản chỉ ghi 1-2 từ khoá thể loại.

---

🧘 Tài liệu bổ sung · Nhạc thiền/relax

## 5 Trường Phái Nhạc Thiền & Prompt Mẫu

8 mẫu prompt hoàn chỉnh, chia theo 5 trường phái âm thanh trị liệu khác nhau — copy thẳng vào ô **Style of Music** và **Lyrics** của Suno để tạo nhạc thiền/relax chuyên nghiệp.

      1

### Thiền Chuông & Tần Số Sound Bath & Solfeggio

Tập trung vào dải tần không gian (drone) ngân dài, tiếng chuông xoay Tây Tạng và chuông pha lê để tạo cảm giác rung động xoa dịu não bộ.

          1A

#### Thiền Chuông Pha Lê & Tần Số Sâu (Deep Crystal Sound Bath)

**Mục đích:** thả lỏng toàn thân, giải tỏa căng thẳng thần kinh trước khi ngủ.

          Style of Music

ambient sound bath, solfeggio frequency style, crystal singing bowls, warm analog synth pad drone, lush long reverb, spatial audio, ultra slow tempo, 40 bpm, peaceful, tranquil, floating, no drums, no beat, no percussion, no bass drop


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Continuous Sub Bass Drone Intro]
[Resonating Crystal Bowls Layer]
[Warm Floating Synth Pad Swell]
[Deep Resonance Hold]
[Slow Outro Fade Out]


          1B

#### Chuông Xoay Tây Tạng & Tần Số 432Hz (Tibetan Bowls & Healing Frequencies)

**Mục đích:** thiền định chuyên sâu, đưa sóng toàn bộ cơ thể về trạng thái thư giãn.

          Style of Music

tibetan singing bowls resonance, 432Hz solfeggio ambient vibe, deep metallic harmonics, continuous warm drone background, spatial soundscape, slow evolving texture, meditative, serene, ultra slow tempo, no beat, no drums


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Single Deep Tibetan Bowl Strike]
[Continuous Harmonic Resonance]
[Layered Low Pitch Chime Swells]
[Harmonic Reverb Decay Outro]


      2

### Thiền Thiên Nhiên Nature Soundscape Meditation

Kết hợp âm hưởng không gian tự nhiên với các nốt nhạc tối giản, giúp người nghe có cảm giác ngắt kết nối với thế giới bên ngoài.

          2A

#### Tiếng Sông Suối & Guitar Gỗ Nhẹ (Flowing Stream & Acoustic Swells)

**Mục đích:** thư giãn không gian làm việc, đọc sách, tĩnh tâm.

          Style of Music

organic nature ambient, flowing river water soundscape, gentle stream SFX, soft acoustic guitar swells, warm synth pad, subtle wind chimes, lush long reverb, immersive environmental audio, slow motion, peaceful, 42 bpm, no drums, no percussion


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Flowing Water Soundscape Intro]
[Soft Acoustic Guitar Arpeggio]
[Warm Ambient Pad Fade In]
[Gentle Wind Chime Accents]
[Water Soundscape Outro Fade Out]


          2B

#### Tiếng Mưa Rơi & Piano Tối Giản (Gentle Rain & Minimalist Piano)

**Mục đích:** nhạc nền dễ ngủ, tạo cảm giác ấm áp trong không gian riêng tư.

          Style of Music

rain ambient meditation, gentle rainfall soundscape, morning forest birdsong, soft minimal piano, sustained warm pads, serene nature soundscape, spatial audio, 40 bpm, calm, floating, no drums, no beat


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Gentle Rain Soundscape Intro]
[Minimal Piano Melodic Notes]
[Warm Atmospheric Pad]
[Soft Rain and Reverb Decay Outro]


      3

### Nhạc Phật Thiền Tông Phương Đông East Asian Zen / Temple Meditation

Chất liệu mộc mạc, đậm chất không gian thiền viện Phương Đông với tiếng Mõ, Chuông Chùa, Sáo Trúc và Đàn Tranh.

          3A

#### Thiền Viện Tĩnh Lặng (Sáo Trúc, Mõ Gỗ & Chuông Đại Hồng)

**Mục đích:** tụng kinh, ngồi thiền, thưởng trà, tạo không gian thanh tịnh.

          Style of Music

zen temple meditation, East Asian traditional ambient, soft bamboo flute solo, gentle temple wooden block rhythm, deep bronze temple bell strike, delicate guzheng plucks, natural acoustics, meditative space, ultra slow tempo, serene, contemplative, no drums, no electronic synths


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Deep Bronze Temple Bell Strike]
[Rhythmic Temple Wooden Block Fade In]
[Solitary Bamboo Flute Melody]
[Soft Guzheng Plucked Swells]
[Contemplative Silence and Bell Reverb Outro]


          3B

#### Hòa Tấu Cổ Cầm & Tiếng Mõ Thiền (Guqin & Temple Woodblock)

**Mục đích:** sâu lắng, giúp tâm trí định vị, loại bỏ phiền não.

          Style of Music

traditional guqin ambient, zen buddhism vibe, subtle temple fish wooden block, soft bamboo wind chimes, spacious reverb, ancient eastern temple audio, slow tempo, peaceful, meditative, pure acoustic instruments, no modern beat, no synth


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Spacious Guqin Intro]
[Steady Soft Temple Wooden Block]
[Bamboo Wind Chimes Accent]
[Meditative Guqin Sustained Notes]
[Reverb Outro Fade Out]


      4

### Nhạc Phật Tây Tạng & Mật Tông Tibetan Esoteric Soundscapes

Đặc trưng bởi âm điệu huyền bí, dải trầm sâu từ giọng tụng kinh trầm dồn, kèn tù và Dungchen và chuông đồng Tây Tạng.

          4A

#### Giọng Tụng Trầm Mật Tông & Chuông Tù Và (Tibetan Monastic Chanting & Dungchen)

**Mục đích:** thiền định nâng cao, giải phóng năng lượng tiêu cực, tạo không gian linh thiêng.

          Style of Music

tibetan mantra ambient, deep throat chanting drone, low pitch monk chanting style, dungchen horn swells, singing bowls resonance, tingsha cymbals, mystical esoteric soundscape, spatial audio, slow evolving drone, hypnotic, trance meditation, no drums, no uptempo percussion


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Low Monk Chanting Drone Intro]
[Singing Bowl Resonance]
[Dungchen Horn Atmospheric Swell]
[Tingsha Cymbal Chime]
[Deep Hypnotic Chanting Drone Outro]


      5

### Thiền & Spa Hiện Đại New Age Spa / Modern Zen

Chất liệu mang tính đương đại, kết hợp giữa Piano thanh thoát, dây Cello không gian và các lớp nền synth pad mịn màng.

          5A

#### Spa Thư Giãn & Trị Liệu Tâm Lý (Minimalist Piano & Cello Pads)

**Mục đích:** dùng trong các spa cao cấp, phòng tập Yoga, không gian trị liệu tâm lý.

          Style of Music

new age spa meditation, modern zen ambient, minimalist soft piano, warm ethereal synth pads, legato cello swells, spatial acoustic reverb, delicate, elegant, relaxing, stress relief, 45 bpm, no drums, no beat, no heavy bass


          Lyrics (thẻ lệnh cấu trúc)

[Instrumental]
[Soft Piano Intro]
[Warm Ethereal Synth Pad Swell]
[Expressive Legato Cello Melody]
[Minimalist Piano and Pad Harmony]
[Slow Reverb Fade Out]


### ⚙️ Quy trình nhập prompt trên Suno

        Custom Mode
        Bật `ON`

        Instrumental
        Bật `ON` — bắt buộc để không xuất hiện lời hát ngẫu nhiên.

        Style of Music
        Nhập toàn bộ đoạn mã trong ô "Style of Music" tương ứng ở trên.

        Lyrics
        Nhập các khối thẻ lệnh `[Instrumental]`, `[Intro]`, `[Outro]`... ở ô "Lyrics" tương ứng.

        Negative / Exclusion Keywords
        Giữ nguyên các từ khoá `no drums`, `no beat`, `no percussion` ở cuối Style Prompt.

---

🎸 Tài liệu bổ sung · Bossa Nova

## Bảng Prompt Suno AI: Bossa Nova

5 mẫu prompt Bossa Nova hoàn chỉnh kèm phân tích ý nghĩa từng từ khoá — hiểu vì sao mỗi token được chọn, để bạn tự biến tấu cho những thể loại khác.

    Primary Genre+
    Sub-genre/Mood+
    Key Instruments+
    Vocal Style+
    Production/Mix Quality+
    Tempo/BPM

    Lưu ý kỹ thuật

Luôn nhập các prompt này vào khung **"Style of Music"** trong chế độ Custom Mode của Suno. Giới hạn prompt dưới 120-150 ký tự để AI tập trung nhất.

        1

#### Classic Bossa

        Prompt chuẩn cho Suno AI

classic bossa nova, Brazilian warmth, nylon-string guitar, soft fingerstyle, breathy female vocal, close-mic, relaxed, 100 BPM


Phân tích ý nghĩa các từ khoá

- **nylon-string guitar, fingerstyle**: Ép Suno tạo ra tiếng guitar mộc mây nylon chuẩn acoustic.

- **breathy female vocal, close-mic**: Giọng nữ thều thào áp sát micro, tạo không gian cự ly gần (intimate).

- **100 BPM**: Giữ nhịp độ thư thái chuẩn mực.

        2

#### Jazz Bossa

        Prompt chuẩn cho Suno AI

jazz bossa, cool jazz harmony, tenor saxophone solo, warm Rhodes piano, upright bass, brushed drums, smooth male vocal, sophisticated, 110 BPM


Phân tích ý nghĩa các từ khoá

- **tenor saxophone solo, Rhodes piano**: Nhạc cụ chủ đạo tạo màu sắc Jazz phòng trà.

- **brushed drums**: Khống chế bộ trống chỉ dùng chổi rơm, tránh tiếng trống đánh dùi quá mạnh làm hỏng chất Bossa.

- **upright bass**: Tiếng bass mộc trầm dầy.

        3

#### Samba-Bossa

        Prompt chuẩn cho Suno AI

samba-bossa, upbeat Brazilian groove, pandeiro percussion, cuica, fast nylon guitar batida, lively, bright, tropical vibe, 125 BPM


Phân tích ý nghĩa các từ khoá

- **pandeiro, cuica**: Chỉ định rõ nhạc cụ gõ Brazil để AI không dùng trống Pop.

- **batida**: Từ khóa chuyên môn chỉ kỹ thuật gõ/quạt chả nhịp Samba trên guitar của João Gilberto.

- **125 BPM**: Đẩy tốc độ lên cao tạo sự tươi vui.

        4

#### Lo-Fi Bossa

        Prompt chuẩn cho Suno AI

lo-fi bossa nova, chillhop, dusty vinyl crackle, warm jazzy chords, soft electric piano, mellow muted trumpet, relaxed urban lounge, 85 BPM


Phân tích ý nghĩa các từ khoá

- **chillhop, dusty vinyl crackle**: Kích hoạt hiệu ứng đĩa than cổ cũ và nhịp beat nảy nhẹ.

- **mellow muted trumpet**: Tiếng kèn Trumpet gắn bịt sordin tạo không khí hoài niệm, êm dịu.

- **85 BPM**: Nhịp chậm đặc trưng Lo-Fi.

        5

#### Bossa Orchestral

        Prompt chuẩn cho Suno AI

bossa nova ballad, lush orchestral strings, romantic sweeping violins, gentle acoustic guitar, melancholic, saudade, cinematic mix, 88 BPM


Phân tích ý nghĩa các từ khoá

- **lush orchestral strings, sweeping violins**: Dàn dây điện ảnh làm nền.

- **saudade**: Từ tiếng Bồ Đào Nha mô tả nỗi buồn man mát/sự hoài niệm đặc trưng của Bossa Nova. Suno hiểu rất rõ cảm xúc từ token này.
