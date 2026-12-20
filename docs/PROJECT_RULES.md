# PROJECT_RULES.md — Wavrik · Media Downloader PRO

ปรับให้ตรงกับแอปรุ่น 2.5.0 (หน้าต่าง Wavi) หน้าตาของแต่ละส่วนอยู่ใน [DESIGN.md](DESIGN.md)

กฎนี้เป็นแหล่งอ้างอิงหลัก โดยเรียงความสำคัญ: security/data integrity → correctness → accessibility/UX → maintainability → performance → visual polish

## Code limits

- Production Python ทุกไฟล์ต้องไม่เกิน **150 physical lines**
- function/method ไม่เกิน 35 บรรทัด, class ไม่เกิน 120 บรรทัด
- parameter ไม่เกิน 6 ตัว หากมากกว่านั้นใช้ dataclass/config object
- nesting ไม่เกิน 3 ชั้น และหนึ่งฟังก์ชันทำงานที่สังเกตได้เพียงอย่างเดียว
- ไฟล์ทั้งหมดต้องใช้ `snake_case.py`

## Architecture

- UI ห้ามทำ network, yt-dlp หรือเขียนไฟล์ดาวน์โหลดโดยตรง
- domain/service ห้าม import UI
- หนึ่งงานดาวน์โหลดต้องมี session และ cancellation token ของตนเอง
- ห้าม mutable global downloader state
- queue manager/thread pool ต้องบังคับ `maxConcurrentDownloads`
- download job ใช้ state `queued → downloading → processing → completed|failed|cancelled`
- UI เก็บสถานะของแถวแยกจาก state ของ job (ดู Download workflow)
- preset ต้องเป็น typed model ห้ามใช้ audio bitrate แทน video height
- completed ได้เมื่อพบ output file จริงเท่านั้น

## Download workflow

- ทุกอย่างอยู่ในหน้าต่างเดียว (`src/ui/wavi`): ช่องลิงก์กับเมนูชนิดไฟล์ การ์ดตัวอย่าง รายการไฟล์ และแผงด้านขวาหนึ่งแผง
- เมนูชนิดไฟล์ข้างช่องลิงก์ใช้กับลิงก์ที่กำลังจะโหลด งานที่เริ่มแล้วต้องใช้ค่าเดิมจนจบ
- แถวในรายการบอกชนิดไฟล์ แต่ไม่มีตัวเลือกซ้ำในทุกแถว
- แถวมีสถานะ `read`, `queue`, `load`, `stop`, `fail` หรือ `ok` (`FileItem.state`)
- ปุ่มหลักเปลี่ยนชื่อตามสิ่งที่จะเกิด เช่น `เช็กลิงก์`, `โหลด`, `โหลดทั้งหมด`
- ตั้งค่าใช้กับค่าของทั้งแอป เช่น โฟลเดอร์ สี ภาษา จำนวนงานพร้อมกัน ล็อกอิน และการอัปเดต ห้ามมีเมนูชนิดไฟล์ซ้ำ

## URL and network

- รับเฉพาะ `http` และ `https`
- ปฏิเสธ URL ที่ฝัง username/password, local file scheme และ scheme อื่น
- normalize ก่อนตรวจ duplicate และตัด tracking parameter ที่รู้จัก
- network ทุกครั้งมี connect/read timeout
- จำกัดขนาด thumbnail และตรวจ content type
- network ห้ามทำงานบน UI thread
- error ที่แสดงผู้ใช้ต้องแก้ไขได้และไม่แสดง exception ดิบ

## Persistence and logging

- settings/history มี schema version และ validate ตอน load
- เขียน JSON แบบ temp → flush/fsync → atomic replace
- shared persistence ใช้ lock
- ไฟล์เสียหายต้อง backup ก่อนเริ่มใหม่
- history เก็บ actual file path, size, status และ error summary
- Logger รองรับ `exc_info`; error handler ห้ามล้มจาก logging
- ห้าม log cookies, token หรือ URL query ที่มีข้อมูลลับ
- ห้าม `print()` ใน production modules

## GitHub updates and security

- Update check ใช้ public GitHub Releases API ผ่าน background worker เท่านั้น
- ต้องระบุ GitHub API version, timeout และ User-Agent
- In-app package download เปิดได้เมื่อ release เป็น immutable และ asset มี GitHub SHA-256 digest
- ต้องตรวจ SHA-256 ก่อน atomic rename และให้ผู้ใช้ยืนยันก่อนดาวน์โหลด
- ห้าม auto-run installer; auto-install ต้องมี publisher signature/attestation verification เพิ่มเติม
- release ต้องไม่รวม `.git`, cache, logs, settings, history หรือ agent metadata
- path ของ FFmpeg ต้องกำหนดและตรวจได้ชัดเจน
- ห้ามข้าม DRM หรือเพิ่มกลไกหลบข้อจำกัดการเข้าถึง

## UX and accessibility

- ผู้ใช้ใหม่ต้องทำ flow `เปิด → วางลิงก์ → เลือกตัวเลือก → ดาวน์โหลด → เปิดไฟล์` ได้โดยไม่ใช้ terminal
- minimum window 760×600 และทดสอบที่ 760, 900, 1200, 1440px
- body text อย่างน้อย 9pt, target 10pt
- contrast ปกติอย่างน้อย 4.5:1
- interactive target ควรสูงอย่างน้อย 38–40px
- ทุก action ใช้คำกริยาชัดเจน และ status ห้ามสื่อด้วยสีอย่างเดียว
- icon-only control ต้องมี accessible name/tooltip; ห้ามใช้ emoji เป็น functional icon
- แผงตั้งค่าต้อง scroll ได้ และ theme เปลี่ยนกับ widget ที่มีอยู่ทันที
- ใช้ locale เดียวต่อหน้าจอ ห้ามไทย/อังกฤษปนใน active locale
- แสดง warning เมื่อผู้ใช้ต้องทำบางอย่างเท่านั้น ห้ามใช้ persistent success banner ที่ไม่ช่วยตัดสินใจ

## Visual design

- **ห้าม gradient ทุกชนิด** ใน QSS/CSS/asset ที่สร้างเพื่อ UI ข้อยกเว้นเดียวคือไอคอนแอป (`Downloader/assets/icon/*.svg` → `app.ico`) ซึ่งเป็นภาพแบรนด์ ไม่ใช่ส่วนประกอบของ UI
- ห้าม accent glow, glassmorphism, blur และ colored drop shadow
- component/page ห้ามมี inline stylesheet ที่กำหนดสี
- สีอยู่ใน semantic token files เท่านั้น ยกเว้นข้อมูลตัวเลือก accent
- ใช้ solid surface + border สร้าง hierarchy
- radius สูงสุด 12px ยกเว้นวงกลม
- ห้าม decorative side stripe หนากว่า 1px
- accent ไม่เกินประมาณ 10% ของพื้นที่หน้าจอ
- red ใช้กับ error/destructive เท่านั้น

## Anti AI-slop

- ใช้ control ของเดสก์ท็อปที่คนคุ้นเคย ห้ามประดิษฐ์วิธีใช้แปลกเพื่อให้ดู “ล้ำ”
- ห้าม nested cards, card grid ที่ไม่มีเหตุผล, badge จำนวนมาก, metric ปลอม หรือ testimonial
- ห้าม hero copy, หัวข้อขนาดยักษ์, marketing filler และคำกว้าง ๆ เช่น revolutionary, game-changing, magic, seamless experience
- ปุ่มต้องบอกผลลัพธ์ เช่น `โหลดทั้งหมด`, `เปลี่ยน`, `ล็อกอิน` ไม่ใช้ `Get started` หรือ `Learn more`
- ห้าม emoji icon, gradient text, excessive rounding และ motion ที่ไม่ได้บอกสถานะ
- ทุก panel ต้องตอบคำถามเชิงงานอย่างน้อยหนึ่งข้อ; ถ้าไม่มี action/state/information ที่จำเป็นให้ลบออก
- หน้าว่างต้องสอนขั้นต่อไป และหน้าผิดพลาดต้องมีทางแก้

`python tools/check_ai_slop.py` จับได้เฉพาะรูปแบบที่ค้นจากข้อความ: gradient, glass, glow, เงา, emoji ใน UI, radius เกิน 12px, แถบสีข้าง, คำโฆษณา และปุ่มที่ไม่บอกผลลัพธ์ ก่อนออก release ต้องเปิดแอปแล้วตอบเอง:

1. มี panel ใดที่ลบแล้วผู้ใช้ยังทำงานได้เหมือนเดิมไหม ถ้ามีให้ลบ
2. มีคำที่ฟังดีแต่ไม่บอกว่ากดแล้วจะเกิดอะไรไหม
3. ข้อมูลเดียวกันแสดงซ้ำในตั้งค่าและในหน้าต่างหลักไหม
4. สีหรือการตกแต่งแย่งความสนใจจากงานหลักไหม
5. คนที่เปิดครั้งแรกตอบได้ไหมว่าจะได้ไฟล์แบบไหน ไฟล์ไปอยู่ที่ไหน และต้องกดอะไรต่อ
6. ที่ 760×600 ทุกปุ่มยังกดได้ ไม่ถูกบีบหรือซ้อนกันไหม

## Testing and Definition of Done

ทุก bug fix ต้องมี regression test และก่อนส่งงานต้องรัน:

```bash
python -m compileall -q src main.py
python tools/check_rules.py
python tools/check_ai_slop.py
ruff check src tests
pytest -q
```

งานถือว่าเสร็จเมื่อ flow ทำงาน end-to-end, loading/error/cancel/empty/update states ครบ, ไม่มีไฟล์เกิน limit, ไม่มี gradient/AI-slop pattern, tests ผ่าน และเอกสารตรงกับ implementation
