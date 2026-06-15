# Revit Family Status Tracker

โปรแกรม Standalone สำหรับสแกนไฟล์ Revit ใน Library แล้วอัปเดตสถานะและวันที่ลง Excel ผู้ใช้งานทั่วไปให้เปิด `Manuals\MTC_Family_Tracker_Manual.html`

## วิธีใช้งานสำหรับผู้ใช้ทั่วไป

ดับเบิลคลิก `Run_Revit_Tracker.bat` แล้วโปรแกรมจะแสดงหน้าต่างตามลำดับ:

1. เลือกไฟล์ Excel ต้นฉบับ
2. ตั้งชื่อและตำแหน่งไฟล์ Excel ผลลัพธ์
3. เลือกโฟลเดอร์ Main Library
4. เลือกโฟลเดอร์ Development Library

Path ที่เลือกใช้เฉพาะการรันรอบนั้นและจะไม่ถูกบันทึกลง `config.json` ผู้ใช้จึงไม่ต้องเปิดหรือแก้ JSON เพื่อเริ่มงาน

## โครงสร้างโฟลเดอร์

```text
update_family_status\
|-- Python\update_family_status.py
|-- Manuals\
|-- Archive\
|-- config.json
|-- config.example.json
|-- Run_Revit_Tracker.bat
`-- README.md
```

## config.json เก็บอะไร

JSON เก็บเฉพาะค่ามาตรฐานร่วมที่ไม่ผูกกับเครื่อง:

- `sheet_name`: ชื่อ Sheet ข้อมูลหลัก
- `log_sheet_name`: ชื่อ Sheet บันทึกประวัติ
- `allowed_extensions`: นามสกุลไฟล์ที่ต้องสแกน

ไฟล์ JSON ไม่รองรับคอมเมนต์ ห้ามเพิ่ม `//` หรือ `#`

## การรันแบบอัตโนมัติ

สำหรับ Task Scheduler หรือผู้ดูแลระบบ สามารถส่ง Path ผ่าน command line โดยไม่บันทึกใน JSON:

```bat
python Python\update_family_status.py ^
  --input "C:\Data\Family Control.xlsx" ^
  --output "C:\Data\Family Control_Automated.xlsx" ^
  --main-lib "R:\Main Library" ^
  --dev-lib "R:\Development Library"
```

ต้องระบุ argument ทั้ง 4 ค่า หากไม่ระบุ โปรแกรมจะเปิดหน้าต่างเลือก Path

## Dependency

- Windows และ Microsoft Excel
- Python ที่มี `tkinter`
- Package `pywin32`

## ขั้นตอนแก้ไข Script

1. สำรอง Source ใน `Archive\Source_Backups\YYYY-MM-DD`
2. ทดสอบกับ Excel สำเนาและ Library ขนาดเล็ก
3. ตรวจ Syntax ด้วย `python -m py_compile Python\update_family_status.py`
4. ทดสอบการกด Cancel และตรวจว่าไฟล์ต้นฉบับไม่ถูกแก้
5. ทดสอบ GUI และ command-line mode
6. อัปเดต `config.example.json`, Manual และ README เมื่อเพิ่ม config key

## ข้อควรระวัง

- Output ต้องไม่เป็นไฟล์เดียวกับ Excel ต้นฉบับ
- ควรปิด Excel เป้าหมายก่อนรัน
- Network Drive ต้องเชื่อมต่อและผู้ใช้ต้องมีสิทธิ์อ่าน
- `config.json` ไม่ควรมี Path, credential หรือข้อมูลส่วนตัว

## ป้ายคอมเมนต์

ค้นหา `[USER CONFIG]`, `[PATH]`, `[DEPENDENCY]` และ `[DO NOT EDIT]` ใน `.py` และ `.bat`
