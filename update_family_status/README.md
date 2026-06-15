# Revit Family Status Tracker

โปรแกรม Standalone สำหรับสแกนไฟล์ Revit ใน Library แล้วอัปเดตสถานะและวันที่ลง Excel ผู้ใช้งานทั่วไปให้เปิด `Manuals\MTC_Family_Tracker_Manual.html`

## โครงสร้างโฟลเดอร์

```text
update_family_status\
|-- Python\update_family_status.py
|-- Manuals\
|-- Archive\
|-- Run_Revit_Tracker.bat
`-- README.md
```

เครื่องมือนี้ไม่ใช้ `config.json` ค่า Path, ชื่อ Sheet และนามสกุลไฟล์อยู่ใน `class Config` ตอนต้นของ `Python\update_family_status.py`

## จุดตั้งค่าใน Python

ค้นหา `[USER CONFIG]` และ `[PATH]` ใน `class Config`:

- `FILE_PATH`: Excel ต้นฉบับ
- `OUTPUT_PATH`: Excel ผลลัพธ์
- `SHEET_NAME`: Sheet ข้อมูลหลัก
- `LOG_SHEET_NAME`: Sheet บันทึกประวัติ
- `MAIN_LIB_PATH`: Main Library
- `DEV_LIB_PATH`: Development Library
- `ALLOWED_EXTENSIONS`: นามสกุลไฟล์ที่สแกน

Path ในไฟล์ใช้ Python raw string เช่น `r"R:\Folder\Subfolder"` หากแก้ชื่อ Sheet ต้องตรงกับ Excel ทุกตัวอักษร

## วิธีใช้งานปกติ

1. ผู้ดูแลตรวจค่าใน `class Config` ให้ถูกต้อง
2. ผู้ใช้ดับเบิลคลิก `Run_Revit_Tracker.bat`
3. โปรแกรมใช้ Path และชื่อ Sheet จาก Python โดยอัตโนมัติ
4. ตรวจสรุปผลใน Terminal และไฟล์ Excel ผลลัพธ์

## เลือก Path ชั่วคราว

หากต้องการทดสอบ Path อื่นโดยไม่แก้ Python:

```bat
python Python\update_family_status.py --select-paths
```

หรือส่ง Path ให้ครบผ่าน command line:

```bat
python Python\update_family_status.py ^
  --input "C:\Data\Family Control.xlsx" ^
  --output "C:\Data\Family Control_Automated.xlsx" ^
  --main-lib "R:\Main Library" ^
  --dev-lib "R:\Development Library"
```

## Dependency

- Windows และ Microsoft Excel
- Python และ Package `pywin32`
- `tkinter` ใช้เฉพาะโหมด `--select-paths`

## ขั้นตอนแก้ไข

1. สำรอง Source ใน `Archive\Source_Backups\YYYY-MM-DD`
2. แก้เฉพาะค่าภายใน `class Config`
3. ตรวจ Syntax ด้วย `python -m py_compile Python\update_family_status.py`
4. ทดสอบกับ Excel สำเนาและ Library ขนาดเล็ก
5. ตรวจว่า Output ไม่ใช่ไฟล์เดียวกับต้นฉบับ
6. อัปเดต Manual เมื่อเพิ่มหรือลบค่าใน `Config`

## ข้อควรระวัง

- Path ใน Python เป็นค่ากลางของเครื่องมือ ผู้รับช่วงต่อต้องตรวจเมื่อ Server หรือ OneDrive เปลี่ยน
- ควรปิด Excel เป้าหมายก่อนรัน
- Network Drive ต้องเชื่อมต่อและผู้ใช้ต้องมีสิทธิ์อ่าน
- ห้ามใส่รหัสผ่านหรือ credential ลงใน Source
