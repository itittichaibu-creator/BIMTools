# Revit Family Combined Extractor

เครื่องมือนี้ดึง Parameter และภาพ Preview/3D จาก Revit Family แล้วส่งออกเป็น Excel/CSV ผู้ใช้งานทั่วไปให้เปิด `Manuals\user_manual.html` ส่วนรายละเอียดส่งมอบอยู่ที่ `Manuals\RevitFamilyCombinedExtractor_Handover.md`

## โครงสร้างโฟลเดอร์

```text
RevitFamilyCombinedExtractor\
|-- CSharp\                 Add-in แยก Revit 2024/2025/2026
|-- Dynamo\                 Dynamo graph
|-- Python\                 Python node และ legacy standalone แยกเวอร์ชัน
|-- Manuals\                User Manual และ Handover
|-- Release\                Package พร้อมติดตั้ง แยกเวอร์ชัน
|-- Archive\                Source backup และ Release เก่า
`-- README.md
```

## เลือกเวอร์ชัน

ใช้ Source, API DLL, `.addin` และ Release ที่ตรงกับ Revit version เท่านั้น ห้ามคัดลอก DLL ระหว่างเวอร์ชัน

## จุดที่ผู้ดูแลอาจต้องแก้

- `[PATH]` ใน `build.bat`: .NET SDK และ Release output
- `[PATH]` ใน `.csproj`: Revit API และ dependency
- `[VERSION]` ใน `.addin`, `.csproj`, Assembly และชื่อ Release
- `[USER CONFIG]` ใน Python/C#: Temp folder, Safe limit, รูปแบบ Excel/CSV, ขนาดภาพ และสี Header
- Dynamo graph: Python engine, Run switch และ Script path

ไฟล์ `.dyn` และ `.json` ไม่รองรับคอมเมนต์มาตรฐาน ให้บันทึกคำอธิบายใน README หรือ Note node

## Build และ Release

1. แก้ Source ใน `CSharp\Revit20XX`
2. ตรวจ API DLL และ dependency
3. รัน `build.bat` ของเวอร์ชันนั้น ผู้ดูแลเดิมเป็นผู้ Build เอง
4. ตรวจ `Release\Revit20XX` ว่ามี `.addin`, DLL และ dependency ครบ
5. ทดสอบ Active Project, Batch Folder และ Multiple Files ด้วย Family สำเนา
6. ตรวจ Excel/CSV, รูปภาพ, Parameter type และไฟล์ชั่วคราว

อย่าใช้โฟลเดอร์ `legacy_standalone`, `bin`, `obj` หรือ `Archive` เป็น Release ปัจจุบัน เว้นแต่กำลังวิเคราะห์ย้อนหลัง

## การติดตั้ง C# Add-in

คัดลอก `.addin` และโฟลเดอร์ Add-in จาก Release ที่ตรงเวอร์ชันไปยัง:

```text
%AppData%\Autodesk\Revit\Addins\20XX\
```

## ข้อควรระวัง

- Batch อาจเปิด Family จำนวนมาก ควรเริ่มจาก Safe limit
- ใช้ Output folder ใหม่หรือไฟล์สำเนาเพื่อป้องกันทับ Report เดิม
- ถ้าแก้รูปแบบ Column ต้องตรวจทั้ง C#, Python, Excel output และ Manual
- Revit 2025/2026 ใช้ CPython3 และ .NET 8 ส่วน Revit 2024 มีข้อจำกัดต่างกัน

## Archive

ก่อนแก้ครั้งใหญ่ให้เก็บ Source เดิมใน `Archive\Source_Backups\YYYY-MM-DD\คำอธิบาย` และห้ามนำ Archive ไปติดตั้งแทน Release

## ป้ายคอมเมนต์

ค้นหา `[USER CONFIG]`, `[PATH]`, `[VERSION]`, `[DEPENDENCY]`, `[OPTIONAL]` และ `[DO NOT EDIT]`
