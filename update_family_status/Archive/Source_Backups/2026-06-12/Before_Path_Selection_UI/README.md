# Revit Family Status Tracker

โปรแกรม Standalone นี้สแกนไฟล์ Revit ใน Library แล้วอัปเดตสถานะและวันที่ลง Excel ผู้ใช้งานทั่วไปให้เปิด `Manuals\MTC_Family_Tracker_Manual.html`

## โครงสร้างโฟลเดอร์

```text
update_family_status\
|-- Python\                 Source หลัก `update_family_status.py`
|-- Manuals\                คู่มือ End User และรายละเอียด config
|-- Archive\                Backup ก่อนแก้
|-- config.json             ค่าจริงของเครื่องนี้
|-- config.example.json     Template สำหรับเครื่องใหม่
|-- Run_Revit_Tracker.bat   ตัวเรียก Python จาก Root folder
`-- README.md
```

## ไฟล์ที่ต้องตั้งค่า

แก้ `config.json` ไม่ต้องแก้ Path ใน Python โดยตรง คีย์หลักได้แก่ Path ของ Excel, Library folders, Sheet/Column mapping และตัวเลือกการจัดรูปแบบ ดูคำอธิบายละเอียดใน `Manuals\README.md`

`config.json` เป็น JSON จึงห้ามใส่คอมเมนต์ `//` หรือ `#` หากต้องอธิบายค่าใหม่ให้เพิ่มใน README และ `config.example.json` โดยยังรักษา JSON ให้ถูกต้อง

## วิธีใช้งาน

1. ติดตั้ง Python และ dependency ตาม Manual
2. คัดลอก `config.example.json` เป็น `config.json` สำหรับเครื่องใหม่
3. แก้ Path และ Column mapping ให้ตรงกับ Excel จริง
4. ดับเบิลคลิก `Run_Revit_Tracker.bat`
5. ตรวจ Log, Excel output และจำนวนไฟล์ที่พบ

Batch ใช้ Path แบบ relative จาก Root folder จึงสามารถย้ายทั้งโฟลเดอร์ได้ แต่ห้ามแยก `Run_Revit_Tracker.bat`, `config.json` และโฟลเดอร์ `Python` ออกจากกัน

## ขั้นตอนแก้ไข Script

1. สำรอง Source และ config ใน `Archive\Source_Backups\YYYY-MM-DD`
2. ทดสอบกับ Excel สำเนาและ Library ขนาดเล็ก
3. ตรวจ Syntax ด้วย `python -m py_compile Python\update_family_status.py`
4. ตรวจกรณีไฟล์ Excel เปิดค้าง, Path เข้าไม่ได้, Sheet ไม่มี และ Column ไม่ตรง
5. อัปเดต `config.example.json`, Manual และ README เมื่อเพิ่ม config key

## ข้อควรระวัง

- Script อาจแก้ Workbook เดิม ให้ปิด Excel และสำรองไฟล์ก่อนรัน
- `config.json` อาจมี Network path เฉพาะองค์กร ไม่ควรเผยแพร่ภายนอก
- ห้ามใส่รหัสผ่านหรือ credential ลง config
- อย่าลบ `config.example.json`; ไฟล์นี้ใช้บอกโครงสร้าง config โดยไม่เปิดเผย Path จริง

## ป้ายคอมเมนต์

ค้นหา `[USER CONFIG]`, `[PATH]`, `[DEPENDENCY]` และ `[DO NOT EDIT]` ใน `.py` และ `.bat`
