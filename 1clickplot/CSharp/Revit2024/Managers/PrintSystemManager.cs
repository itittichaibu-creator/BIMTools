using System;
using System.Collections.Generic;
using System.Drawing.Printing;
using System.IO;
using System.Linq;
using System.Printing;
using System.Text.RegularExpressions;
using System.Threading;

namespace MTC_1ClickPlot.Managers
{
    public class PrintSystemManager
    {
        public static List<string> GetInstalledPrinters()
        {
            var printers = new List<string>();
            foreach (string printer in PrinterSettings.InstalledPrinters)
            {
                printers.Add(printer);
            }
            return printers.OrderBy(p => p, new UI.NaturalSortComparer()).ToList();
        }

        public static string WaitForSpooler(string printerName, int timeoutLimit = 120)
        {
            try
            {
                var printServer = new LocalPrintServer();
                var printQueue = printServer.GetPrintQueue(printerName);
                Thread.Sleep(1000);
                DateTime startTime = DateTime.Now;

                while (true)
                {
                    printQueue.Refresh();
                    if (printQueue.NumberOfJobs == 0)
                    {
                        return "✅ พิมพ์เสร็จสมบูรณ์! ระบบกำลังคืนค่าสี...";
                    }
                    if ((DateTime.Now - startTime).TotalSeconds > timeoutLimit)
                    {
                        return string.Format("⚠️ Timeout {0} วินาที ข้ามการรอและคืนค่าสี...", timeoutLimit);
                    }
                    Thread.Sleep(1000);
                }
            }
            catch
            {
                Thread.Sleep(5000); // Fallback
                return "✅ ส่งคำสั่ง Plot สำเร็จ (Fallback 5s)";
            }
        }

        public static int CalculateSpoolerTimeout(int expectedCount)
        {
            int safeCount = Math.Max(1, expectedCount);
            return Math.Max(120, safeCount * 5);
        }

        public static int CalculatePdfWatchTimeout(int expectedCount)
        {
            int safeCount = Math.Max(1, expectedCount);
            return Math.Max(120, safeCount * 10);
        }

        public static int CalculateCombinedPdfTimeout(int expectedCount)
        {
            int safeCount = Math.Max(1, expectedCount);
            return Math.Max(300, safeCount * 10);
        }

        public static string WatchAndRenameFiles(Dictionary<string, string> renameMap, string outDir)
        {
            try
            {
                int processed = 0;
                int expected = renameMap.Count;
                int timeout = CalculatePdfWatchTimeout(expected);
                DateTime startTime = DateTime.Now;

                while (processed < expected)
                {
                    if ((DateTime.Now - startTime).TotalSeconds > timeout)
                    {
                        return "\n⚠️ หมดเวลารอไฟล์จาก PDF24 (Timeout)";
                    }

                    if (Directory.Exists(Config.TEMP_PDF_FOLDER))
                    {
                        foreach (string filePath in Directory.GetFiles(Config.TEMP_PDF_FOLDER, "*.pdf"))
                        {
                            string filename = Path.GetFileName(filePath);
                            string sheetNumExtracted = null;

                            foreach (var key in renameMap.Keys)
                            {
                                // ค้นหา Sheet Number ในชื่อไฟล์แบบกว้างๆ (เพราะ Revit อาจตั้งชื่อไฟล์ให้ต่างกัน)
                                if (Regex.IsMatch(filename, string.Format(@"\b{0}\b", Regex.Escape(key))))
                                {
                                    sheetNumExtracted = key;
                                    break;
                                }
                            }

                            if (sheetNumExtracted != null)
                            {
                                string desiredName = renameMap[sheetNumExtracted];
                                string newPath = Path.Combine(outDir, desiredName);

                                if (File.Exists(newPath))
                                {
                                    try { File.Delete(newPath); } catch { }
                                }

                                try
                                {
                                    File.Move(filePath, newPath);
                                    processed++;
                                    renameMap.Remove(sheetNumExtracted);
                                }
                                catch { }
                            }
                        }
                    }
                    Thread.Sleep(1000);
                }

                if (processed > 0)
                {
                    return string.Format("\n✅ เปลี่ยนชื่อและย้ายไฟล์สำเร็จ {0} แผ่น", processed);
                }
                return "";
            }
            catch (Exception ex)
            {
                return string.Format("\n❌ Rename Error: {0}", ex.Message);
            }
        }

        public static string WatchAndMoveCombinedFile(string outDir, DateTime printStartedAt, int expectedCount)
        {
            try
            {
                int timeoutSeconds = CalculateCombinedPdfTimeout(expectedCount);
                DateTime waitStartedAt = DateTime.Now;
                DateTime minimumWriteTime = printStartedAt.AddSeconds(-5);

                Directory.CreateDirectory(outDir);

                while ((DateTime.Now - waitStartedAt).TotalSeconds <= timeoutSeconds)
                {
                    if (Directory.Exists(Config.TEMP_PDF_FOLDER))
                    {
                        string sourcePath = Directory
                            .GetFiles(Config.TEMP_PDF_FOLDER, "*.pdf")
                            .Where(path =>
                                Path.GetFileNameWithoutExtension(path)
                                    .IndexOf("Combined_Print", StringComparison.OrdinalIgnoreCase) >= 0)
                            .Where(path => File.GetLastWriteTime(path) >= minimumWriteTime)
                            .OrderByDescending(File.GetLastWriteTime)
                            .FirstOrDefault();

                        if (sourcePath != null)
                        {
                            string destinationPath = Path.Combine(outDir, Path.GetFileName(sourcePath));

                            try
                            {
                                using (FileStream stream = File.Open(
                                    sourcePath,
                                    FileMode.Open,
                                    FileAccess.Read,
                                    FileShare.None))
                                {
                                }

                                if (File.Exists(destinationPath))
                                {
                                    File.Delete(destinationPath);
                                }
                                File.Move(sourcePath, destinationPath);
                                return string.Format(
                                    "\n✅ ย้ายไฟล์ Combined PDF สำเร็จ: {0}",
                                    Path.GetFileName(destinationPath));
                            }
                            catch (IOException)
                            {
                                // PDF24 may still be writing the file.
                            }
                            catch (UnauthorizedAccessException)
                            {
                                // Antivirus or a PDF viewer may briefly lock the file.
                            }
                        }
                    }

                    Thread.Sleep(1000);
                }

                return "\n⚠️ หมดเวลารอไฟล์ Combined PDF จาก PDF24 (Timeout)";
            }
            catch (Exception ex)
            {
                return string.Format("\n❌ Combined PDF Move Error: {0}", ex.Message);
            }
        }
    }
}
