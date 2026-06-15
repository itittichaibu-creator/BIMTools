# Navisworks Clash Reporter (C#)

## 1. วิธีการใช้งาน (User Manual)
1. เปิด Navisworks และดึงไฟล์โมเดลที่ต้องการทำการทดสอบชน (Clash Detective)
2. ติดตั้งและเรียกใช้ Add-in NavisworksClashReporter 
3. โปรแกรมจะดึงข้อมูล Clash ทั้งหมด มาสร้างเป็นรายงานที่มีประสิทธิภาพ พร้อมภาพ Viewport แจกแจงการชนในแต่ละจุด

## 2. คู่มือสำหรับการพัฒนา (Developer Manual)
- **การเชื่อมต่อ:** ใช้ Navisworks API (.NET) ในการเข้าถึงตัว Clash Detective และดึงข้อมูล Test/Result 
- **โฟกัสจุดชน (Viewport):** ควบคุมมุมกล้อง (Camera/Viewpoint) เพื่อจับภาพ (Screenshot) การชนในมุมที่ชัดเจน
- **การอัปเดตโค้ด:** Build โปรเจกต์ด้วย Visual Studio ชี้ Reference ไปยังไลบรารีของ Navisworks (เช่น Autodesk.Navisworks.Api.dll)

## 3. ประโยชน์ของโค้ด (Benefits of the code)
- พัฒนาต่อยอดระบบเพื่อจัดการ Clash แบบโปร เป็น C# เต็มรูปแบบ เร็วและเสถียร
- สร้างรายงานชนที่รวมทั้งรูปภาพ, เลขที่การชน, และพิกัด นำไปใช้ส่งต่อให้ผู้รับเหมาและทีมที่เกี่ยวข้องได้สะดวก

## 4. การนำไปพัฒนาต่อ (Future Development)
- **เชื่อมกับ BCF (BIM Collaboration Format):** เพื่อให้สถาปนิกและวิศวกรส่งจุด Clash คุยกันข้ามซอฟต์แวร์ เช่น โยนเข้า Revit ได้ตรงจุด
- **เชื่อมต่อ Excel (Feature จาก Python):** นำระบบการดึง Viewport และเขียนลง Excel จากเวอร์ชัน Python กลับมารวมเข้าเป็นฟีเจอร์ใหม่

## 5. วิธีการ Build .dll เองผ่าน Powershell 
- ใช้คำสั่ง "&  "Path File ของ dotnet.exe" "Path ของ ไฟล์ csproj (หากในโฟลเดอร์นั้นมีหลายไฟล์csproj)" build -o "ชื่อโฟลเดอร์ อาจจะตั้งเป็นเวอร์ชั่นของโค้ด" 
 ตัวอย่างเช่น ***& "D:\itti\mtc\dotnet-sdk-10\notnet.exe" "G:\It Ex\Handover\BIM Tools\NavisworksClashReporter\CSharp\NavisworksClashReporter Build 2025.csproj" build -o "ReleaseVersion 1.03"***
- จำเป็นต้องติดตั้ง dotnet ลงในเครื่องก่อนที่จะทำการ Build 