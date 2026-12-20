<img src="Downloader/assets/icon/wavrik.svg" width="72" alt="">

# Wavi

[English](README.md) · ไทย

Wavi คือแอป Windows ฟรีสำหรับโหลดคลิปและเพลงจาก YouTube, Facebook, Instagram และอีกกว่า 1,600 เว็บ โหลดแล้วทำเสียงต่อได้เลย ทั้งหาคีย์กับจังหวะ เปลี่ยนคีย์ และแยกเสียงร้อง

**[ดาวน์โหลดสำหรับ Windows](https://github.com/intity01/Wavrik/releases/latest)** (64 บิต ฟรี และเปิดซอร์ส)

![หน้าต่าง Wavi แสดงลิงก์ YouTube ที่ใช้ได้ การ์ดตัวอย่างคลิป Big Buck Bunny และปุ่มโหลด](docs/images/wavi.png)

## ทำอะไรได้บ้าง

- **ดูก่อนโหลด:** วางลิงก์แล้วเห็นชื่อ ความยาว และความชัดสูงสุดที่โหลดได้
- **เลือกชนิดไฟล์ได้:** เสียง MP3, WAV, FLAC หรือคลิป MP4 สูงสุด 2160p, MKV, WEBM, AVI และโหลดทั้งเพลย์ลิสต์ได้
- **ทำเสียงต่อได้:** หาคีย์และ BPM เปลี่ยนคีย์หรือความเร็ว ทำคาราโอเกะ แก้ชื่อเพลงและรูปปก
- **ล็อกอินอยู่ในเครื่องคุณ:** เข้ารหัสด้วย Windows ส่งให้เฉพาะเว็บนั้น และลบได้ทุกเมื่อ
- **เว็บเปลี่ยนก็ยังใช้ได้:** กดอัปเดตตัวช่วยโหลด (yt-dlp) ในแอปได้เลย ไม่ต้องรอ Wavi รุ่นใหม่

แอปมีภาษาไทยและอังกฤษ ธีมสว่างและมืด แต่โหลดจากเว็บที่ล็อกไฟล์ด้วย DRM เช่น Spotify ไม่ได้

## ติดตั้ง

1. เปิด[หน้ารุ่นล่าสุด](https://github.com/intity01/Wavrik/releases/latest) แล้วโหลดไฟล์ที่ลงท้ายด้วย `-Setup.exe`
2. ดับเบิลคลิกเพื่อติดตั้ง ไม่ต้องใช้สิทธิ์ผู้ดูแลระบบ และมี FFmpeg มาให้แล้ว

ถ้าไม่อยากติดตั้ง ให้โหลดไฟล์ `-Windows-x64.zip` แตกไฟล์ แล้วเปิด `Wavi.exe` (รุ่นเก่าชื่อ `MediaDownloaderPRO.exe`)

> Windows SmartScreen อาจเตือน เพราะตัวติดตั้งยังไม่มีลายเซ็นดิจิทัล ให้รัน `Get-FileHash .\*-Setup.exe` ใน PowerShell แล้วเทียบกับไฟล์ `.sha256` ในหน้าเดียวกัน ถ้าตรงกันให้กด **More info → Run anyway**

ถ้าจะแยกเสียงร้อง ต้องติดตั้ง [`audio-separator`](https://github.com/nomadkaraoke/python-audio-separator) เพิ่มเอง

## ช่วยเหลือและพัฒนา

- เจอปัญหาหรือมีไอเดีย: [เปิด issue](https://github.com/intity01/Wavrik/issues/new/choose) เขียนไทยหรืออังกฤษก็ได้
- เจอช่องโหว่: [แจ้งแบบส่วนตัว](SECURITY.md)
- อยากแก้หรือ build แอป: เริ่มที่ [CONTRIBUTING.md](CONTRIBUTING.md)
- แต่ละรุ่นเปลี่ยนอะไร: [CHANGELOG.md](CHANGELOG.md) ล็อกอินกับอัปเดตทำงานอย่างไร: [SIGN_IN_AND_UPDATES.md](docs/SIGN_IN_AND_UPDATES.md)

## สิทธิ์ใช้งาน

[GPL-3.0-or-later](LICENSE) และ[สิทธิ์ของไลบรารีที่แจกไปกับแอป](THIRD_PARTY_NOTICES.md) โหลดเฉพาะเนื้อหาที่คุณมีสิทธิ์ใช้ Wavi ไม่ข้าม DRM และไม่เกี่ยวข้องกับเว็บที่รองรับ

ภาพปกในภาพหน้าจอมาจาก *Big Buck Bunny* © Blender Foundation ([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/))
