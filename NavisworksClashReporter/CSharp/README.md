# Navisworks Clash Reporter (C#)

## การใช้งาน

1. เปิดโมเดลใน Autodesk Navisworks Manage และเตรียม Clash Test ใน Clash Detective
2. ติดตั้ง Bundle ให้ตรงกับเวอร์ชัน Navisworks ที่ใช้งาน
3. เปิดคำสั่ง Navisworks Clash Reporter เพื่อสร้างรายงานพร้อมข้อมูล Clash และภาพ Viewpoint

## เวอร์ชันที่มีในชุดโค้ด

| Navisworks | Project | Release package |
|---|---|---|
| 2023 | `Navisworks2023\NavisworksClashReporter2023.csproj` | `..\Release\NavisworksClashReporter2023.bundle` |
| 2025 | `Navisworks2025\NavisworksClashReporter2025.csproj` | `..\Release\NavisworksClashReporter2025.bundle` |
| 2026 | `Navisworks2026\NavisworksClashReporter2026.csproj` | `..\Release\NavisworksClashReporter2026.bundle` |

โฟลเดอร์ `bin` และ `obj` เป็นไฟล์ชั่วคราวจากการ Build ไม่ใช่ชุดติดตั้งสำหรับ End User

## การ Build

เปิด PowerShell หรือ Command Prompt ในโฟลเดอร์เวอร์ชันที่ต้องการ แล้วรัน:

```bat
build.bat
```

สามารถกำหนด Configuration ได้ เช่น:

```bat
build.bat Release
```

สคริปต์จะลองใช้ .NET SDK ตามลำดับต่อไปนี้:

1. `D:\itti\mtc\dotnet-sdk-10\dotnet.exe`
2. `dotnet` ที่พบใน `PATH`

ตัวอย่างการ Build โดยตรงสำหรับ Navisworks 2025:

```powershell
& "D:\itti\mtc\dotnet-sdk-10\dotnet.exe" build ".\Navisworks2025\NavisworksClashReporter2025.csproj" -c Release
```

หลัง Build สำเร็จ `build.bat` จะจัด Bundle พร้อมติดตั้งไว้ในโฟลเดอร์ `Release` ระดับโปรเจกต์โดยอัตโนมัติ

## การติดตั้ง

คัดลอกโฟลเดอร์ `.bundle` ของเวอร์ชันที่ต้องการจาก `Release` ไปยัง:

```text
%AppData%\Autodesk\ApplicationPlugins\
```

จากนั้นปิดและเปิด Navisworks ใหม่ หากมี Bundle รุ่นเดิมอยู่ ให้สำรองหรือลบรุ่นเดิมก่อนคัดลอกชุดใหม่

## ข้อมูลสำหรับผู้พัฒนาต่อ

- ใช้ Navisworks API สำหรับอ่าน Clash Test, Clash Result และ Viewpoint
- ใช้ `HtmlAgilityPack.dll` เป็น dependency และต้องอยู่ใน Bundle พร้อม DLL หลัก
- `PackageContents.xml` ต้องอยู่ที่รากของ Bundle
- เมื่อต่อยอดข้ามเวอร์ชัน ให้ตรวจ API reference และทดสอบใน Navisworks เวอร์ชันนั้นจริง

## แนวทางพัฒนาต่อ

- รองรับ BCF เพื่อส่งประเด็น Clash ไปยังซอฟต์แวร์อื่น
- เพิ่มการส่งออก Excel และรูปภาพแบบกำหนด Template
- เพิ่มการบันทึก Log และรายงานข้อผิดพลาดสำหรับงานจำนวนมาก
