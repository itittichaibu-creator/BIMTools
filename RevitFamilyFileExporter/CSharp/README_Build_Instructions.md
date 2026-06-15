# คำแนะนำการใช้งานสคริปต์ Build (.bat)

ไฟล์สกุล `.bat` (Batch File) ในโปรเจกต์นี้ มีหน้าที่ช่วยให้คุณสามารถคอมไพล์โค้ด C# (Build) และคัดลอกไฟล์ที่ได้ (DLL และ Addin) ไปยังโฟลเดอร์ Release ได้โดยอัตโนมัติ 

## วิธีการใช้งาน
1. **Build แยกรายเวอร์ชัน**: ให้ดับเบิ้ลคลิกไฟล์ `build_2024.bat`, `build_2025.bat` หรือ `build_2026.bat` 
2. **Build ทุกเวอร์ชันพร้อมกัน**: ดับเบิ้ลคลิกไฟล์ `build_all.bat` (แนะนำ)

## โครงสร้างและการแก้ไขไฟล์ `build.bat` ในโฟลเดอร์ย่อย (เช่น Revit2025\build.bat)
หากคุณจำเป็นต้องเข้าไปดูหรือแก้ไขโค้ดในไฟล์ `.bat` (คลิกขวา -> Edit หรือเปิดด้วย Notepad) ด้านล่างคือคำอธิบายว่าส่วนไหนคืออะไร:

```bat
@echo off
setlocal
pushd "%~dp0"

rem 1. ส่วนตั้งค่า Configuration (Release หรือ Debug)
set "CONFIGURATION=%~1"
if "%CONFIGURATION%"=="" set "CONFIGURATION=Release"

rem 2. ส่วนกำหนดคำสั่ง dotnet (หากคอมพิวเตอร์ของคุณไม่มีคำสั่ง dotnet ใน PATH ให้แก้ตรงนี้)
rem เปลี่ยนบรรทัดล่างเป็น Path เต็ม เช่น set "DOTNET_EXE=C:\Program Files\dotnet\dotnet.exe"
set "DOTNET_EXE=dotnet"

rem 3. ส่วนสั่ง Build ด้วยคำสั่ง dotnet build ไปที่ไฟล์ .csproj
"%DOTNET_EXE%" build "RevitFamilyFileExporter2025.csproj" -c %CONFIGURATION%
if errorlevel 1 exit /b 1

rem 4. ส่วนคัดลอกไฟล์ (Copy) ไปยังโฟลเดอร์ Release
set "SOURCE=bin\%CONFIGURATION%\net8.0-windows"
set "OUTPUT=%~dp0..\..\Release\Revit2025"
set "DEST=%OUTPUT%\RevitFamilyFileExporter"

rem สร้างโฟลเดอร์ปลายทางถ้ายังไม่มี
if exist "%OUTPUT%" rmdir /s /q "%OUTPUT%"
if not exist "%DEST%" mkdir "%DEST%"

rem คัดลอก .addin และ .dll ทั้งหมด
copy /Y "RevitFamilyFileExporter.addin" "%OUTPUT%\" >nul
xcopy /Y /I "%SOURCE%\*" "%DEST%\" >nul

echo Revit 2025 package: %OUTPUT%
popd
endlocal
```
