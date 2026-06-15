# Revit Family Combined Extractor - Handover

**วันที่ปรับปรุง:** 11 มิถุนายน 2026  
**ขอบเขต:** C# Add-in, Dynamo และ Python สำหรับ Revit 2024, 2025 และ 2026

## ภาพรวม

เครื่องมือนี้ใช้ดึงข้อมูล Revit Family และส่งออกเป็นรายงาน Excel รวมถึงมีชุด Python แบบ Standalone/Legacy สำหรับอ้างอิงและพัฒนาต่อ

โครงสร้างหลักยังคงแยกตามรูปแบบการใช้งานเพื่อให้ผู้รับช่วงต่อค้นหาไฟล์ได้ง่าย:

```text
RevitFamilyCombinedExtractor\
|-- CSharp\
|   |-- Revit2024\
|   |-- Revit2025\
|   `-- Revit2026\
|-- Python\
|-- Dynamo\
|-- Manuals\
|-- Release\
`-- Archive\
```

ห้ามอ้างอิงตำแหน่งบนเครื่องผู้พัฒนาเดิม ให้เริ่มค้นหาไฟล์จากโฟลเดอร์ `RevitFamilyCombinedExtractor` นี้เสมอ

## Source Code

- C# Revit 2024 ใช้ .NET Framework 4.8
- C# Revit 2025/2026 ใช้ .NET 8 for Windows
- โค้ด Python หลักอยู่ใน `Python\Revit20XX`
- Source รุ่นเก่าสำหรับอ้างอิงอยู่ใน `legacy_standalone` และไม่ใช่ Release ปัจจุบัน
- Dynamo graph อยู่ใน `Dynamo`

## การ Build C#

เข้าไปในโฟลเดอร์เวอร์ชันที่ต้องการ แล้วรัน:

```bat
build.bat Release
```

สคริปต์จะสร้างชุดพร้อมติดตั้งไว้ที่:

```text
Release\Revit2024
Release\Revit2025
Release\Revit2026
```

`bin` และ `obj` เป็นไฟล์ชั่วคราวจากการ Build ไม่ใช่ชุดติดตั้ง ส่วนไฟล์เก่าหรือแพ็กเกจที่เลิกใช้งานให้เก็บใน `Archive`

## การติดตั้ง C# Add-in

เลือกชุดใน `Release\Revit20XX` ให้ตรงกับ Revit แล้วคัดลอกทั้งไฟล์ `.addin` และโฟลเดอร์ `RevitFamilyCombinedExtractor` ไปยัง:

```text
%AppData%\Autodesk\Revit\Addins\20XX\
```

สำหรับ Revit 2025/2026 ต้องคัดลอก dependency ทั้งโฟลเดอร์ ห้ามคัดลอกเฉพาะ DLL หลัก เพราะมี EPPlus และ .NET dependencies ที่จำเป็น

## การทำงานร่วมกับ Excel

- C# Add-in ใช้ EPPlus สำหรับสร้างรายงาน
- Python Legacy บางชุดใช้ Excel COM Automation ดังนั้นเครื่องที่รันต้องติดตั้ง Microsoft Excel
- ก่อนเปลี่ยน Template, Column หรือ Formatting ให้สำรองไฟล์ตัวอย่างและทดสอบกับโครงการสำเนา

## การรองรับ Revit API

- Revit 2024 ยังใช้ API/.NET Framework คนละฐานกับ Revit 2025/2026
- Revit 2025 ขึ้นไป `ElementId.IntegerValue` อาจต้องเปลี่ยนเป็น `ElementId.Value`
- Source ของ Revit 2025 และ 2026 มีส่วนที่เหมือนกันมาก แต่ควรทดสอบกับ Revit เวอร์ชันเป้าหมายทุกครั้ง
- อย่านำ DLL ที่ Build สำหรับ Revit คนละเวอร์ชันไปติดตั้งสลับกัน

## Checklist ก่อนส่ง Release

1. Build เวอร์ชันเป้าหมายด้วย `build.bat Release`
2. ตรวจว่า `.addin`, DLL หลัก, `.deps.json` และ dependencies อยู่ครบ
3. ติดตั้ง Release ในเครื่องทดสอบ
4. ทดสอบเปิด Add-in, เลือก Family และส่งออก Excel
5. ตรวจชื่อ Sheet, Column, รูปภาพ และข้อมูล Parameter
6. ปิดและเปิด Revit ใหม่เพื่อยืนยันว่า Add-in โหลดได้ตามปกติ
7. ย้าย Release รุ่นเดิมไป `Archive` ก่อนแทนที่ด้วยรุ่นใหม่

## เอกสารสำหรับ End User

คู่มือสำหรับผู้ใช้งานอยู่ที่ `Manuals\user_manual.html` และต้องคงไว้ในรูปแบบ HTML เพื่อเปิดดู Offline ได้โดยไม่ต้องมีเครื่องมือสำหรับนักพัฒนา
