# MTC 1ClickPlot

เอกสารนี้เป็นแผนที่สำหรับดูแล Source Code, Build Output, Release และคู่มือของ 1ClickPlot ผู้ใช้งานทั่วไปให้เปิด `Manuals\MTC_1ClickPlot_Manual.html`

## โครงสร้างโฟลเดอร์

```text
1clickplot\
|-- CSharp\                 Source Add-in แยกตาม Revit version
|   |-- Revit2024\
|   |-- Revit2025\
|   `-- Revit2026\
|-- Dynamo\                 Dynamo graph สำหรับใช้งานหรืออ้างอิง
|-- Python\                 Python node แยกตาม Revit version
|-- Manuals\                คู่มือ End User แบบ HTML
|-- Release\                Package ที่พร้อมติดตั้ง แยกตาม Revit version
|-- Archive\                สำเนาเก่าและ Source backup ห้ามใช้ติดตั้งโดยตรง
`-- README.md
```

## เลือกไฟล์ให้ตรงเวอร์ชัน

ห้ามนำ DLL หรือ Python script ข้าม Revit version แม้ชื่อคล้ายกัน Revit 2024 ใช้ .NET Framework 4.8 ส่วน Revit 2025-2026 ใช้ `net8.0-windows` และ API คนละชุด

| Revit | Source | Release |
|---|---|---|
| 2024 | `CSharp\Revit2024` | `Release\Revit2024` |
| 2025 | `CSharp\Revit2025` | `Release\Revit2025` |
| 2026 | `CSharp\Revit2026` | `Release\Revit2026` |

## จุดที่ผู้ดูแลอาจต้องแก้

- `[PATH]` ใน `build.bat`: ตำแหน่ง .NET SDK และ Release output
- `[PATH]` ใน `.csproj`: ตำแหน่ง `RevitAPI.dll` และ `RevitAPIUI.dll`
- `[USER CONFIG]` ใน `Config.cs` หรือ Python: ชื่อ Printer, Temp folder, Parameter และ Timeout
- `[VERSION]` ใน `.addin`, `.csproj` และชื่อโฟลเดอร์: ต้องตรงกับ Revit version

ไฟล์ `.dyn` และ `.json` ไม่รองรับคอมเมนต์มาตรฐาน ห้ามแทรก `//` หรือ `#` เพราะอาจทำให้ไฟล์เปิดไม่ได้ ให้บันทึกคำอธิบายใน README แทน

## Build และ Release

1. แก้ Source ใน `CSharp\Revit20XX`
2. ตรวจ API DLL ใน `lib\RevitAPI`
3. รัน `build.bat` จากโฟลเดอร์เวอร์ชันนั้น ผู้ดูแลเดิมเป็นผู้ Build เอง
4. ตรวจผลลัพธ์ใน `Release\Revit20XX`
5. ตรวจว่ามี `.addin`, โฟลเดอร์ `MTC_1ClickPlot` และ `MTC_1ClickPlot.dll`
6. ทดสอบ Print จริงทั้ง PDF24 และการย้ายไฟล์จาก `C:\Revit_PDF_Temp`

อย่าใช้ไฟล์ใน `bin`, `obj` หรือ `Archive` เป็น Release และอย่าแก้ DLL โดยตรง

## การติดตั้ง C# Add-in

คัดลอก `.addin` และโฟลเดอร์ `MTC_1ClickPlot` จาก Release ที่ตรงเวอร์ชันไปยัง:

```text
%AppData%\Autodesk\Revit\Addins\20XX\
```

ต้องติดตั้ง PDF24 และตั้ง Auto-Save ให้ส่งไฟล์ไป `C:\Revit_PDF_Temp` หากเปลี่ยน Temp path ต้องแก้ทั้ง PDF24 และโค้ดให้ตรงกัน

## กติกา Archive

ก่อนแก้ครั้งใหญ่ให้สร้าง `Archive\Source_Backups\YYYY-MM-DD\คำอธิบาย` และเก็บเฉพาะไฟล์ก่อนแก้ ห้ามวาง Build ใหม่ปะปนกับ backup เดิม

## ตรวจหลังแก้

- Add-in โหลดใน Revit version เป้าหมาย
- รายชื่อ Printer และ Print Setting แสดงถูกต้อง
- สีชั่วคราวถูกคืนค่าหลัง Print
- Combined/Separated PDF ถูกสร้างและย้ายไป Output folder
- Timeout ไม่ทำให้ Revit ค้าง
- Manual และ README ตรงกับพฤติกรรมล่าสุด

## ป้ายคอมเมนต์

- `[USER CONFIG]` ค่าใช้งานที่แก้ได้
- `[PATH]` Path ที่อาจต่างกันในแต่ละเครื่อง
- `[VERSION]` ค่าเฉพาะ Revit version
- `[DEPENDENCY]` โปรแกรมหรือ Library ภายนอก
- `[OPTIONAL]` ตัวเลือกที่ไม่จำเป็นต่อการทำงานหลัก
- `[DO NOT EDIT]` ค่า identity หรือโครงสร้างที่ไม่ควรเปลี่ยนโดยไม่เข้าใจผลกระทบ
