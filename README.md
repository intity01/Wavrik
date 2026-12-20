# Wavrik · Media Downloader PRO

[![Latest release](https://img.shields.io/github/v/release/intity01/Wavrik)](https://github.com/intity01/Wavrik/releases/latest)
[![CI](https://github.com/intity01/Wavrik/actions/workflows/ci.yml/badge.svg)](https://github.com/intity01/Wavrik/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

แอป Windows สำหรับโหลดคลิปและเพลงจาก YouTube, Facebook, Instagram และอีกกว่า 1,600 เว็บ วางลิงก์ ดูตัวอย่าง แล้วกดโหลด จากนั้นหาคีย์กับจังหวะ เปลี่ยนคีย์ หรือแยกเสียงร้องต่อได้ในแอปเดียวกัน

**[ดาวน์โหลดรุ่นล่าสุด](https://github.com/intity01/Wavrik/releases/latest)** (Windows 64 บิต ฟรี)

![หน้าต่าง Wavi แสดงลิงก์ YouTube ที่ใช้ได้ การ์ดตัวอย่างคลิป Big Buck Bunny และปุ่มโหลด](docs/images/wavi.png)

## จุดเด่น

- **หน้าต่างเดียวจบ**: ช่องลิงก์ การ์ดตัวอย่าง รายการไฟล์ และแผงด้านขวา ใช้คีย์บอร์ดได้ทั้งหมด
- **บอกก่อนโหลด**: รู้ทันทีว่าลิงก์ใช้ได้ไหม และคลิปชัดสุดเท่าไร เว็บที่ล็อกไฟล์ด้วย DRM (เช่น Spotify) โหลดไม่ได้
- **ชนิดไฟล์**: เสียง MP3, WAV, FLAC และอื่นๆ คลิป MP4 สูงสุด 2160p, MKV, WEBM และ AVI
- **เครื่องมือเสียง**: หาคีย์และ BPM เปลี่ยนคีย์และความเร็ว ทำคาราโอเกะ แปลงไฟล์ แก้ชื่อและรูปปก และชุด DJ (แยกเสียงร้องต้องติดตั้ง `audio-separator` เพิ่ม)
- **ล็อกอินเว็บเก็บในเครื่อง**: ใช้ล็อกอินจาก Firefox หรือไฟล์ `cookies.txt` เข้ารหัสด้วย Windows DPAPI ส่งให้เว็บนั้นเว็บเดียว และลบได้ทุกเมื่อ
- **yt-dlp อัปเดตแยกจากแอป**: ตรวจลายเซ็น ทดลองก่อนใช้ และกลับรุ่นก่อนได้
- **ภาษาไทยและอังกฤษ** ธีมสว่างและมืด

## ติดตั้ง

1. เปิด[หน้ารุ่นล่าสุด](https://github.com/intity01/Wavrik/releases/latest) แล้วดาวน์โหลดไฟล์ที่ลงท้ายด้วย `-Setup.exe`
2. ดับเบิลคลิกเพื่อติดตั้ง ไม่ต้องใช้สิทธิ์ผู้ดูแลระบบ และมี FFmpeg มาให้แล้ว
3. เปิดจาก Start Menu

ไม่อยากติดตั้ง ให้โหลดไฟล์ `-Windows-x64.zip` แตกไฟล์ แล้วเปิด `MediaDownloaderPRO.exe`

> Windows SmartScreen อาจเตือน เพราะตัวติดตั้งยังไม่มีลายเซ็นดิจิทัล ให้เทียบ SHA-256 กับไฟล์ `.sha256` ในหน้าเดียวกันก่อน แล้วกด **More info → Run anyway**

```powershell
Get-FileHash .\MediaDownloaderPRO-*-Setup.exe -Algorithm SHA256
```

## โครงสร้างโฟลเดอร์

```text
Wavrik/
├─ Downloader/
│  ├─ main.py            จุดเริ่มของแอป
│  ├─ assets/icon/       ต้นฉบับไอคอน (SVG)
│  ├─ src/core/          ตั้งค่า อัปเดต และล็อกอิน
│  ├─ src/domain/        ตรวจลิงก์และดาวน์โหลด
│  ├─ src/services/      เครื่องมือเสียงและประวัติ
│  ├─ src/ui/wavi/       หน้าต่างหลัก
│  ├─ src/ui/splash/     ภาพเปิดแอป
│  ├─ src/ui/theme/      สี ฟอนต์ และมาสคอต
│  ├─ tests/             เทสต์
│  └─ tools/             ตัวตรวจกฎและตัวสร้างไอคอน
├─ docs/                 กฎ ดีไซน์ และวิธีทำงานของล็อกอินกับอัปเดต
├─ .github/              CI, release และแบบฟอร์มแจ้งปัญหา
├─ RunApp.bat            เปิดแอปจาก source
├─ build_windows.bat     สร้าง .exe, ตัวติดตั้ง และ zip
└─ MediaDownloaderPRO.spec, installer.iss
```

## สำหรับนักพัฒนา

ต้องมี Python 3.12 และวาง `ffmpeg.exe` ไว้ที่โฟลเดอร์แรกของ repo ถ้าจะใช้เครื่องยนต์เปลี่ยนคีย์ R3 ให้วาง `rubberband.exe` กับ `sndfile.dll` ด้วย

**ติดตั้งและเปิดแอป** (PowerShell) หรือดับเบิลคลิก `RunApp.bat` ให้ทำทั้งหมดนี้แทน

```powershell
git clone https://github.com/intity01/Wavrik.git
cd Wavrik
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r Downloader/requirements-dev.txt
cd Downloader
python main.py
```

**เทสต์และตรวจโค้ด** (ในโฟลเดอร์ `Downloader`)

```powershell
pytest -q
ruff check .
python tools/check_rules.py
python tools/check_ai_slop.py
```

**สร้างตัวติดตั้ง** (ในโฟลเดอร์แรกของ repo ต้องมี [Inno Setup 6](https://jrsoftware.org/isinfo.php) ผลลัพธ์อยู่ใน `dist\`)

```powershell
.\build_windows.bat
```

## เอกสาร

| เอกสาร | เรื่อง |
| --- | --- |
| [CHANGELOG.md](CHANGELOG.md) | สิ่งที่เปลี่ยนในแต่ละรุ่น |
| [CONTRIBUTING.md](CONTRIBUTING.md) | วิธีส่ง pull request และออก release (issue เขียนไทยหรืออังกฤษก็ได้) |
| [docs/PROJECT_RULES.md](docs/PROJECT_RULES.md) | กฎของโค้ด ความปลอดภัย และ UI |
| [docs/DESIGN.md](docs/DESIGN.md) | สี ไอคอน และหน้าต่างหลัก |
| [docs/SIGN_IN_AND_UPDATES.md](docs/SIGN_IN_AND_UPDATES.md) | ล็อกอินเว็บและการอัปเดตทำงานอย่างไร |
| [SECURITY.md](SECURITY.md) | แจ้งช่องโหว่ |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | สิทธิ์ใช้งานของไลบรารีที่แจกไปกับแอป |

## สิทธิ์ใช้งาน

Wavrik ใช้ [GPL-3.0-or-later](LICENSE) โหลดเฉพาะเนื้อหาที่คุณมีสิทธิ์ใช้ โปรเจกต์นี้ไม่ข้าม DRM และไม่เกี่ยวข้องกับเว็บที่รองรับ

ภาพปกในภาพหน้าจอมาจาก *Big Buck Bunny* © Blender Foundation ([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/))
