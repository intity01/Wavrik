# Changelog

รูปแบบอ้างอิง [Keep a Changelog](https://keepachangelog.com/) และใช้ [Semantic Versioning](https://semver.org/)

## [Unreleased]

## [2.6.0] - 2026-12-21

### Added
- วาวี่บอกสถานะในแอป: รอระหว่างอ่านลิงก์ ตั้งใจทำงานตอนแยกเสียงหรือแปลงไฟล์ ดีใจเมื่อไฟล์เสร็จ เศร้าเมื่อโหลดไม่สำเร็จ และเรียกเมื่อมีรุ่นใหม่ ปิดเอฟเฟกต์ภาพเคลื่อนไหวใน Windows แล้วจะเป็นภาพนิ่ง
- ใช้แอปได้ทั้งหมดด้วยคีย์บอร์ด: เห็นเส้นขอบรอบจุดที่อยู่ทุกปุ่ม กด Enter บนแถวที่พลาดเพื่อลองใหม่ หยุดงานที่กำลังโหลดจากเมนูของแถว และเลื่อนตำแหน่งเพลงด้วยลูกศร
- โปรแกรมอ่านจออ่านชื่อปุ่มและช่องครบ และพูดเมื่ออ่านลิงก์เสร็จ ไฟล์เสร็จ โหลดไม่สำเร็จ หรือมีข้อความแจ้ง
- ใช้สีตามธีมคอนทราสต์ของ Windows เมื่อเปิดไว้ และเปลี่ยนตามทันที
- ปรับคีย์และความเร็วพร้อมกันในแผงข้าง เห็นคีย์และ BPM ใหม่เป็นคำ ฟังตัวอย่าง 25 วินาทีก่อนทำไฟล์ และกดคืนค่าเดิมได้
- แก้ชื่อเพลง ศิลปิน อัลบั้ม และรูปปกในแผงข้าง ชื่อใหม่ขึ้นในรายการทันที
- เลือกหลายไฟล์ด้วย Ctrl+คลิก, Shift+คลิก หรือ Ctrl+Space แล้วใช้เครื่องมือเสียงกับทุกไฟล์ในครั้งเดียว

### Changed
- แอป ตัวติดตั้ง และไฟล์ดาวน์โหลดใช้ชื่อ Wavi แทน MediaDownloaderPRO ติดตั้งทับรุ่นเก่าได้ การตั้งค่าและประวัติอยู่ครบ ถ้าเคยปักหมุดแอปไว้บนแถบงานให้ปักใหม่

### Removed
- หน้าต่างเครื่องมือเสียงแบบเก่า แผงดีเจ และป้ายสีคีย์ Camelot งานที่ยังใช้ย้ายเข้าแผงข้างแล้ว
- ค้นชื่อเพลงทางออนไลน์ (AcoustID) ซึ่งใช้ไม่ได้ในแอปที่ติดตั้ง

## [2.5.0] - 2026-12-20

### Added
- ภาพเปิดแอปแบบเคลื่อนไหว ปิดเมื่อแอปพร้อมจริง ถ้าเปิดนานจะบอกว่ากำลังทำอะไร ถ้าค้างหรือล้มเหลวมีปุ่มให้เลือก และเป็นภาพนิ่งเมื่อปิดเอฟเฟกต์ภาพเคลื่อนไหวใน Windows

### Changed
- ไอคอนแอปใหม่: วาวี่เส้นหมึกตัวเดียวกับในแอป ขนาด 16 ถึง 32 พิกเซลวาดแยกให้คมบนแถบงาน
- หน้าต่างเปิดเร็วขึ้น เพราะโหลดฟอนต์และส่วนอื่นของแอปไปพร้อมกันเบื้องหลัง

### Fixed
- ไอคอนมุมจอเป็นไอคอนของแอป แทนรูปลูกศรของ Windows
- ติดตั้งทับรุ่นเก่าแล้ว Windows อ่านไอคอนใหม่ทันที
- ชื่อภาษาญี่ปุ่นและจีนไม่แสดงเป็นตัวพิกเซลแล้ว
- แถวจากประวัติเก่าและแถวที่โหลดซ้ำมีภาพปก ลิงก์ YouTube ขอภาพจากเซิร์ฟเวอร์ภาพของ YouTube เฉพาะแถวที่เห็นบนจอ และเก็บไว้ในเครื่อง
- รางเลื่อนไม่เป็นลายจุด และปุ่มในแผงตั้งค่าจัดแนวตรงกัน

## [2.4.0] - 2026-12-19

### Added
- หน้าต่างใหม่ Wavi: ช่องวางลิงก์ช่องเดียว การ์ดตัวอย่าง รายการไฟล์ และแผงด้านขวา
- ล็อกอินเว็บจาก Firefox หรือไฟล์ cookies.txt เก็บแบบเข้ารหัสในเครื่อง และส่งให้เว็บนั้นเว็บเดียว
- อัปเดต yt-dlp แยกจากแอป ตรวจลายเซ็น ทดลองก่อนใช้ และกลับรุ่นก่อนได้ ([รายละเอียด](docs/SIGN_IN_AND_UPDATES.md))
- ตัวแจ้งอัปเดตมุมขวาบนของทุกหน้า บอกชื่อไฟล์ที่กำลังดาวน์โหลด เปอร์เซ็นต์ และขนาด (เช่น `42%  54.1 / 128.4 MB`) ยกเลิกและลองใหม่ได้

### Changed
- ตรวจหาอัปเดตอัตโนมัติเป็นค่าเริ่มต้น ตอนเปิดโปรแกรมและวันละครั้ง ปิดได้ในตั้งค่า หัวข้อเวอร์ชันและอัปเดต (สวิตช์เดิมไม่เคยทำงาน)
- ปิด Cobalt เป็นค่าเริ่มต้น เพราะเซิร์ฟเวอร์สาธารณะไม่ตอบถ้าไม่มีคีย์

### Fixed
- เลือก WEBM หรือ OGG แล้วได้ไฟล์ชนิดนั้นจริง รวมถึงลิงก์ไฟล์ตรง
- **YouTube**: ดาวน์โหลดจาก YouTube ได้อีกครั้ง แอปเคยบังคับรายชื่อ `player_client` และ `player_skip` เอง ซึ่งพังเมื่อ YouTube เปลี่ยนระบบ แม้ใช้ yt-dlp ตัวล่าสุด ตอนนี้ใช้ค่าที่ yt-dlp ดูแลให้
- ข้อความเมื่อเว็บต้นทางเปลี่ยนระบบ บอกให้ตรวจหาอัปเดต แทนที่จะให้ไปตรวจอินเทอร์เน็ต
- เมื่อ YouTube ขอให้ยืนยันว่าไม่ใช่บอท แอปบอกว่า YouTube จำกัดเครือข่ายนี้อยู่และให้รอ แทนที่จะบอกว่ารายการนั้นต้องล็อกอิน
- แถบแจ้งเตือนที่ปิดไปแล้วไม่ทำให้เกิด error เมื่อมีแถบใหม่ขึ้นมาอีกครั้ง

## [2.3.0] - 2026-11-20

### Added
- **Cobalt engine (ทางเลือก)**: ดาวน์โหลดผ่าน Cobalt API พร้อม chunked streaming, การยกเลิก และ fallback ไปยัง Native/yt-dlp อัตโนมัติ
- **Turbo download**: ดาวน์โหลดแบบ multi-segment HTTP Range ตั้งค่าได้จากหน้า Settings พร้อมรองรับ manifest และ stream ที่หยุดตอบสนอง
- **DJ Suite**: dual-deck transport, crossfader, harmonic/tempo sync
- **Spectrogram & beat grid**: แสดงผล spectrogram และ beat grid ที่ซิงก์กับ BPM และตำแหน่งเล่น
- **4-stem separation**: แยก vocals/drums/bass/other พร้อมฟังทีละ stem
- **Audio tagging & fingerprint**: แก้ไข metadata แบบ lossless หลายฟอร์แมตผ่าน FFmpeg, Chromaprint (NumPy ล้วน) และค้นหา AcoustID/MusicBrainz

### Changed
- แยกโมดูลขนาดใหญ่ (Cobalt, Turbo, native manifest, history, audio tools page, tag dialog, library card) ให้ทุกไฟล์อยู่ในเกณฑ์ 150 บรรทัดของ `docs/PROJECT_RULES.md`
- FFmpeg watchdog ตรวจจับ stream ที่หยุดนิ่งแทน timeout ตายตัว 300 วินาที และแสดงข้อความที่ผู้ใช้เข้าใจได้
- ย้ายเอกสารออกแบบและกฎโปรเจกต์ไปที่ `docs/`
- ตัวติดตั้งไม่ต้องใช้สิทธิ์ผู้ดูแลระบบ (เลือกติดตั้งทุกผู้ใช้ได้) และปิดโปรแกรมที่เปิดอยู่ก่อนอัปเดต
- เวอร์ชันของ installer และไฟล์ release อ่านจาก `Config.VERSION` / git tag ที่เดียว

### Fixed
- ตัวแก้ไข tag อ่านค่า tag เดิมไม่ได้ในแอปที่ติดตั้ง (แสดงชื่อไฟล์แทน) เพราะต้องใช้ ffprobe ซึ่งไม่ได้แนบมา ตอนนี้อ่านด้วย ffmpeg.exe ที่แนบมาได้เลย
- Scheduled yt-dlp compatibility check ล้มทุกสัปดาห์เพราะไม่มี FFmpeg บน runner — ตอนนี้ใช้ action `setup-ffmpeg` ร่วมกับ CI และ release
- สถิติ history ไม่ล้มเมื่อ `fileSize` เป็น `null`
- แก้บั๊กจาก code review ด้าน network, tagging และ updater (ดู `tests/test_*_review_*.py`)

### Infrastructure
- เพิ่ม CI ทุก push/PR, Dependabot, issue/PR templates, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.gitattributes`

## [2.2.0] - 2026-11-07

Phase 4 — Packaging, Installer & Release
- **ตัวติดตั้ง Windows Installer (Inno Setup)**: เพิ่มสคริปต์ `installer.iss` สำหรับคอมไพล์ `MediaDownloaderPRO-v2.2.0-Setup.exe` พร้อมสร้างทางลัดบน Start Menu และ Desktop รวมถึงลงทะเบียนในระบบ Add/Remove Programs (Apps & Features) อย่างสมบูรณ์
- **แพ็กเกจ Portable Zip**: สร้าง `MediaDownloaderPRO-v2.2.0-Windows-x64.zip` พร้อมไฟล์ตรวจสอบความถูกต้อง `.sha256` สำหรับการใช้งานแบบพกพาโดยไม่ต้องติดตั้ง
- **ระบบ CI/CD Release อัตโนมัติ (GitHub Actions)**: แก้ไขปัญหา Critical B1 โดยเพิ่มขั้นตอนดาวน์โหลด `ffmpeg.exe` เวอร์ชัน 8.1.1 (Essentials Build) ที่ผ่านการรับรองและตรวจค่าแฮช SHA-256 อัตโนมัติใน `.github/workflows/release.yml` พร้อมเผยแพร่ทั้ง Installer และ Portable Zip
- **ระบบตรวจจับ AI Stem Separation และคำแนะนำการใช้งาน**: ตรวจสอบความพร้อมของ `audio-separator` และ GPU หากยังไม่ได้ติดตั้ง จะแสดงข้อความแนะนำขั้นตอนการติดตั้งชัดเจนแทนการลดระดับไปใช้ DSP แบบเงียบ
- **ปรับปรุงข้อกำหนดสิทธิ์ใช้งาน (Third-Party Notices)**: เพิ่มประกาศสิทธิ์ใช้งานสำหรับ `NumPy` (BSD-3-Clause) และ `packaging` (Apache-2.0 / BSD-2-Clause) ใน `THIRD_PARTY_NOTICES.md`

## [2.1.0]

Phase 3 — UI/UX Redesign & Precision Pro-Utility
- **สถาปัตยกรรมการออกแบบใหม่ (Wavrik Key Colors & Precision Pro-Utility)**: ออกแบบหน้าจอตามข้อกำหนดใน `docs/DESIGN.md` สลับธีมสว่าง/มืดได้ ป้ายคีย์และ waveform แสดงสีตามวงล้อ Camelot 1–12
- **Downloads (Compact Command Toolbar)**: ยุบรวมการตั้งค่า Media Type, Format/Quality, Download Engine และ Save Location ไว้ในแถบควบคุมระนาบเดียว
- **Library (Unified Media & Analysis Table)**: แสดงประวัติไฟล์ดาวน์โหลดจริง จัดการสถานะ และบันทึกผลวิเคราะห์ Key, Camelot, BPM ลงในแคชถาวร
- **Audio Tools (Studio Inspector & DSP Rack)**: วิเคราะห์ Key / Camelot / BPM, ปรับ Pitch Shift (-12 ถึง +12 st), Time-Stretch (0.5x ถึง 2.0x), พร้อมระบบแยกเสียงร้อง/ดนตรี (Stem Separation) และระบบ Phase-Locked Bit-Perfect
- **Single-Locale UX**: รองรับภาษาไทยและอังกฤษแบบสมบูรณ์โดยไม่ผสมภาษา (No Tinglish) และรองรับการนำทางด้วยคีย์บอร์ด (Tab Navigation Order)

## [2.0.x]

การปรับปรุงความปลอดภัยและประสิทธิภาพ (Phase 2a – 2d)
- **Phase 2d (Security Hardening)**: ป้องกัน Path Traversal ครอบคลุม Windows drive-relative path, ป้องกัน UNC Path bypass, ตรวจสอบความยาวของ Content-Length และป้องกันความผิดพลาดจาก slash key
- **Phase 2c (Performance & DSP Optimization)**: แปลงลูปการประมวลผลสัญญาณเสียงทั้งหมด (BPM spectral flux, HPCP chroma extraction, Rubber Band rendering) ให้เป็น Vectorized Operations ด้วย NumPy พร้อมทั้งเลื่อนการโหลดโมดูล PyQt6 ใน CLI startup
- **Phase 2b (Subprocess & Player Stability)**: เพิ่มการยกเลิกกระบวนการภายนอกที่ปลอดภัย, ปรับปรุงการเลื่อนตำแหน่งเล่นเสียง (Audio Transport Seeking) ให้ราบรื่น และบันทึกแคชผลวิเคราะห์ทันที
- **Phase 2a (Worker & Cache Reliability)**: แยก Cancellation Token สำหรับแต่ละงานดาวน์โหลด, จำกัดขนาดหน่วยความจำแคช และปรับปรุงการระบุพาธไฟล์ให้แม่นยำ
