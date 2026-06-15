# Navisworks Clash Reporter

เอกสารนี้เป็นคู่มือส่งมอบสำหรับดูแล Source Code, Build, Release และ Python Script ของ Navisworks Clash Reporter

เครื่องมือนี้มี 2 workflow แยกจากกัน:

1. **C# Add-in** ทำงานภายใน Autodesk Navisworks และติดตั้งด้วย `.bundle`
2. **Python Standalone** อ่าน XML/HTML Report จาก Navisworks แล้วอัปเดตข้อมูลและรูปภาพลง Excel

> ชุดปัจจุบันไม่มีไฟล์ Dynamo graph โดยตรง Python Script เป็นโปรแกรม GUI แบบ Standalone ไม่ได้ใช้ `IN[0]` หรือ `OUT` ของ Dynamo

## โครงสร้างโฟลเดอร์

```text
NavisworksClashReporter\
|-- README.md                         เอกสารส่งมอบหลักไฟล์นี้
|-- CSharp\
|   |-- README.md                     รายละเอียดการพัฒนา C#
|   |-- Navisworks2023\
|   |-- Navisworks2025\
|   `-- Navisworks2026\
|-- Python\
|   |-- nwd_xml_html_import.py        Python GUI ตัวหลัก
|   `-- README.md                     รายละเอียด Python
|-- Manuals\
|   `-- Navisworks_Clash_Reporter_Manual.html
|-- Release\
|   |-- NavisworksClashReporter2023.bundle\
|   |-- NavisworksClashReporter2025.bundle\
|   `-- NavisworksClashReporter2026.bundle\
`-- Archive\
    |-- README.md
    |-- Legacy_Combined_PackageContents.xml
    `-- Source_Backups\
```

### ความหมายของแต่ละโฟลเดอร์

- `CSharp`: Source Code, project file, API reference และ Build script แยกตาม Navisworks version
- `Python`: โปรแกรม Standalone สำหรับนำ XML/HTML Report ไปอัปเดต Excel
- `Manuals`: คู่มือ HTML สำหรับ End User เปิดดู Offline
- `Release`: Bundle ล่าสุดที่พร้อมนำไปติดตั้ง
- `Archive`: ไฟล์ย้อนหลังและสำเนาก่อนแก้ไข ไม่ควรนำไปติดตั้งแทน Release
- `bin` และ `obj`: ไฟล์ชั่วคราวจากการ Build ไม่ใช่ชุดติดตั้ง

## C# Add-in

### เวอร์ชันและ Project

| Navisworks | Project file | Release bundle |
|---|---|---|
| 2023 | `CSharp\Navisworks2023\NavisworksClashReporter2023.csproj` | `Release\NavisworksClashReporter2023.bundle` |
| 2025 | `CSharp\Navisworks2025\NavisworksClashReporter2025.csproj` | `Release\NavisworksClashReporter2025.bundle` |
| 2026 | `CSharp\Navisworks2026\NavisworksClashReporter2026.csproj` | `Release\NavisworksClashReporter2026.bundle` |

แต่ละเวอร์ชันมีไฟล์สำคัญดังนี้:

```text
Navisworks20XX\
|-- MainAddIn.cs
|-- Logic\
|   |-- ClashDataExtractor.cs
|   `-- ExcelReportUpdater.cs
|-- UI\
|-- lib\NavisworkAPI\
|-- NavisworksClashReporter20XX.csproj
|-- PackageContents.xml
`-- build.bat
```

### หน้าที่ของไฟล์สำคัญ

- `MainAddIn.cs`: จุดเริ่มต้นของ Add-in และคำสั่งที่ Navisworks เรียก
- `Logic\ClashDataExtractor.cs`: อ่าน Clash Test, Result, Status และ Viewpoint
- `Logic\ExcelReportUpdater.cs`: จัดการข้อมูลรายงานและ Excel
- `UI`: หน้าต่างและ Event ของผู้ใช้
- `PackageContents.xml`: บอก Navisworks ว่า Bundle นี้รองรับเวอร์ชันใดและ DLL อยู่ที่ไหน
- `build.bat`: Build project และประกอบ Bundle ลง `Release`

## วิธี Build C#

เข้าไปในโฟลเดอร์เวอร์ชันที่ต้องการ เช่น:

```powershell
cd "G:\It Ex\Handover\BIM Tools\NavisworksClashReporter\CSharp\Navisworks2026"
```

จากนั้นรัน:

```bat
build.bat Release
```

ถ้าไม่ระบุ Configuration สคริปต์จะใช้ `Release` เป็นค่าเริ่มต้น

Build script จะลองใช้ `D:\itti\mtc\dotnet-sdk-10\dotnet.exe` และถ้าไม่พบจะใช้ `dotnet` จาก `PATH` ของ Windows

หลัง Build สำเร็จจะได้:

```text
Release\NavisworksClashReporter20XX.bundle\
|-- PackageContents.xml
`-- Contents\20XX\
    |-- NavisworksClashReporter.dll
    |-- HtmlAgilityPack.dll
    `-- NavisworksClashReporter.pdb
```

ไม่ควรใช้ `dotnet build -o Release` แทน `build.bat` เพราะจะได้เพียง Build Output และอาจไม่มีโครงสร้าง Bundle หรือ `PackageContents.xml` ที่ถูกต้อง

## การติดตั้ง C# Add-in

1. ปิด Navisworks
2. เลือก Bundle ที่ตรงกับ Navisworks version
3. คัดลอก Bundle ทั้งโฟลเดอร์ไปยัง `%AppData%\Autodesk\ApplicationPlugins\`

ตัวอย่าง Navisworks 2026:

```text
%AppData%\Autodesk\ApplicationPlugins\NavisworksClashReporter2026.bundle
```

Bundle แยกชื่อกันตามปี จึงติดตั้งร่วมกันได้โดยไม่เขียนทับกัน การอัปเดตให้แทนที่เฉพาะ Bundle ของปีนั้น

## การแก้ไข C# Source

### ป้าย Comment สำหรับผู้รับช่วงต่อ

ไฟล์ที่ผู้ดูแลอาจต้องปรับมี Comment กำกับด้วยป้ายต่อไปนี้:

- `[USER CONFIG]`: ค่าที่แก้ได้เมื่อรูปแบบงานหรือ Template เปลี่ยน
- `[PATH]`: Path ของโปรแกรม, API หรือไฟล์ที่อาจต่างกันในแต่ละเครื่อง
- `[VERSION]`: ค่าที่ต้องสัมพันธ์กับ Navisworks version
- `[DEPENDENCY]`: Library ที่ต้องมีใน Project และ Release Bundle
- `[OPTIONAL]`: ค่าเสริมที่เปลี่ยนได้ แต่ต้องทดสอบผลลัพธ์
- `[DO NOT EDIT]`: ค่าโครงสร้างสำคัญ ห้ามแก้แยกเพียงจุดเดียว

ก่อนแก้ ให้ค้นหาป้ายเหล่านี้ใน `build.bat`, `PackageContents.xml`, `.csproj`, `.cs` และ Python Script แล้วอ่าน Comment รอบบรรทัดนั้นก่อน

### จุดที่แก้บ่อย

| ต้องการเปลี่ยน | ไฟล์ที่ต้องตรวจ |
|---|---|
| ตำแหน่ง `dotnet.exe` | `CSharp\Navisworks20XX\build.bat` ตรง `[PATH]` |
| ตำแหน่ง Navisworks API DLL | `.csproj` ตรง `<HintPath>` |
| ชื่อ/คำอธิบาย Add-in | `MainAddIn.cs` ตรง `PluginAttribute` |
| Navisworks version ใหม่ | `PackageContents.xml`, `.csproj`, `build.bat` และชื่อ Bundle |
| ชื่อ Folder `RESOLVED` | `Logic\ClashDataExtractor.cs` และ Python Script |
| รูปแบบชื่อไฟล์ผลลัพธ์ | `Logic\ExcelReportUpdater.cs` และ Python Script |
| ตำแหน่ง Column ใน Excel | `Logic\ExcelReportUpdater.cs` และ Python Script |
| ขนาดรูปใน Excel | `ClashDataExtractor.cs`, `ExcelReportUpdater.cs` และ Python Script |

อย่าแก้เพียงเวอร์ชันเดียว หากกฎนั้นควรเหมือนกันใน Navisworks 2023, 2025 และ 2026

### ถ้าแก้ Logic ที่ทุกเวอร์ชันควรเหมือนกัน

ตรวจและแก้ไฟล์เดียวกันใน `Navisworks2023`, `Navisworks2025` และ `Navisworks2026` เช่น:

- `MainAddIn.cs`
- `Logic\ClashDataExtractor.cs`
- `Logic\ExcelReportUpdater.cs`
- `UI\MainWindow.xaml`
- `UI\MainWindow.xaml.cs`

หลังแก้ให้ Build และทดสอบแต่ละ Navisworks version แยกกัน ห้ามคัดลอก DLL ข้ามเวอร์ชัน

### ถ้าเพิ่ม Dependency

1. เพิ่ม Reference หรือ Package ใน `.csproj` ของเวอร์ชันที่เกี่ยวข้อง
2. ตรวจว่า DLL dependency ถูกสร้างใน `bin`
3. แก้ `build.bat` ให้คัดลอก dependency เข้า Bundle
4. ตรวจ Bundle ใน `Release` ว่ามีไฟล์ครบ

### ถ้าเปลี่ยนชื่อ DLL หรือโฟลเดอร์

ต้องแก้พร้อมกันทั้ง:

- `AssemblyName` ใน `.csproj`
- `ModuleName` ใน `PackageContents.xml`
- ชื่อไฟล์ที่คัดลอกใน `build.bat`
- README และ Manual ที่กล่าวถึงชื่อเดิม

### ถ้าเพิ่ม Navisworks version ใหม่

1. คัดลอก Source จากเวอร์ชันที่ใกล้ที่สุดเป็น `CSharp\Navisworks20XX`
2. เปลี่ยนชื่อ `.csproj` และ API references ให้ตรงกับ Navisworks ใหม่
3. สร้าง `PackageContents.xml` ที่ประกาศเฉพาะปีนั้น
4. ตั้งชื่อ Bundle เป็น `NavisworksClashReporter20XX.bundle`
5. แก้ `build.bat` ให้ใช้ `Contents\20XX`
6. เพิ่มข้อมูลเวอร์ชันใหม่ใน README และ Manual
7. Build และทดสอบใน Navisworks เวอร์ชันจริง

## Python Standalone

ไฟล์หลักคือ `Python\nwd_xml_html_import.py`

Python workflow ใช้:

- XML Export จาก Navisworks เป็นแหล่งข้อมูลหลักสำหรับชื่อ Viewpoint, Folder, Status และวันที่
- โฟลเดอร์ HTML Export สำหรับค้นหาไฟล์รูปภาพของแต่ละ Viewpoint
- Excel `.xlsx` ที่มี Sheet เป้าหมายสำหรับอัปเดตข้อมูล

### Dependencies

ต้องติดตั้ง Python, Microsoft Excel และ Package ต่อไปนี้:

```powershell
python -m pip install customtkinter openpyxl xlwings pillow beautifulsoup4
```

### วิธีใช้งาน Python

1. Export Navisworks Report เป็น XML
2. Export Report เดิมเป็น HTML แบบ Tabular พร้อมรูปภาพ
3. เตรียม Excel Template `.xlsx`
4. รัน `python ".\Python\nwd_xml_html_import.py"`
5. เลือก Excel, Sheet, XML, โฟลเดอร์ HTML และ Building ในหน้าต่างโปรแกรม
6. กด `อัปเดตข้อมูลลง Excel`

Script จะอัปเดตสถานะรายการเดิม เพิ่ม Clash ใหม่ และฝังรูปภาพลง Excel

## การแก้ไข Python Script

### จุดสำคัญใน Script

- `get_buildings_from_xml`: อ่าน Root View Folder เป็นรายชื่ออาคาร
- `parse_navisworks_xml`: อ่าน Viewpoint, Folder, Status และวันที่จาก XML
- `attach_html_images`: จับคู่ชื่อ Viewpoint กับรูปภาพจาก HTML
- `run_process`: ตรวจ Input, อัปเดต Excel และแทรกรูปภาพ
- ส่วนท้ายของไฟล์: สร้างหน้าต่าง GUI ด้วย CustomTkinter

### ก่อนแก้ Script

1. คัดลอกไฟล์เดิมไปเก็บใน `Archive\Source_Backups\YYYY-MM-DD\Python`
2. ใช้ Excel, XML และ HTML สำเนาสำหรับทดสอบ
3. อย่าทดสอบกับ Excel ฉบับใช้งานจริงเพียงชุดเดียว

### ถ้าแก้โครงสร้าง XML/HTML

- XML เป็น Source of Truth ห้ามเปลี่ยนไปใช้ HTML เป็นข้อมูลหลักโดยไม่ตรวจผลกระทบ
- การจับคู่ชื่อใช้ทั้ง `normalize_title` และ `loose_title`
- ทดสอบชื่อที่มีช่องว่าง, HTML entity, ตัวอักษรพิเศษและชื่อซ้ำ
- ทดสอบกรณี HTML ไม่มีรูปหรือ path รูปเสีย

### ถ้าแก้ Excel Template

ตรวจ Column mapping ใน `run_process` โดยเฉพาะ Item number, Folder type, Clash title, Priority, Date, Image, Status และ Responsible by

ควรทดสอบทั้งการอัปเดตรายการเดิม การเพิ่มรายการใหม่ และการฝังรูปภาพ

### ตรวจ Syntax หลังแก้ Python

```powershell
python -m py_compile ".\Python\nwd_xml_html_import.py"
```

คำสั่งนี้ตรวจ Syntax เท่านั้น ยังไม่ยืนยันว่า XML, HTML และ Excel ทำงานถูกต้อง

## การจัดการ Release และ Archive

- `Release` เก็บเฉพาะ Bundle ล่าสุดที่พร้อมติดตั้ง
- เมื่อจะเปลี่ยน Release ให้ย้าย Bundle เดิมไป `Archive` ก่อน
- ห้ามนำไฟล์จาก `bin`, `obj` หรือ `Archive` ไปแจกแทน Release
- ไม่ควรลบ `PackageContents.xml` ออกจาก Bundle
- PDB มีประโยชน์สำหรับ Debug แต่ไม่จำเป็นต่อการใช้งานทั่วไป
- `Legacy_Combined_PackageContents.xml` เป็นรูปแบบ Bundle รวมแบบเก่า เก็บไว้อ้างอิงเท่านั้น

## Checklist ก่อนส่งมอบ Release

1. Build ด้วย `build.bat Release`
2. ตรวจว่า Bundle name มีปีและไม่ชนกับเวอร์ชันอื่น
3. ตรวจ `PackageContents.xml` ว่า `ModuleName` ชี้ DLL ที่มีอยู่จริง
4. ตรวจ `NavisworksClashReporter.dll` และ `HtmlAgilityPack.dll`
5. ติดตั้ง Bundle ใน `%AppData%\Autodesk\ApplicationPlugins`
6. เปิด Navisworks และตรวจว่า Add-in โหลดได้
7. ทดสอบกับ Clash Test สำเนา
8. ตรวจ Excel Report, Status, Viewpoint และรูปภาพ
9. อัปเดต README/Manual หาก workflow หรือชื่อไฟล์เปลี่ยน

## คู่มือ End User

คู่มือ HTML อยู่ที่ `Manuals\Navisworks_Clash_Reporter_Manual.html`

ควรคงไฟล์ HTML นี้ไว้เพื่อให้ End User เปิดดู Offline ได้ และอัปเดตทุกครั้งที่ขั้นตอนติดตั้งหรือใช้งานเปลี่ยน
