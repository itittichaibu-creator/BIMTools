using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using Autodesk.Revit.DB;

namespace RevitFamilyFileExporter.Managers
{
    public class FamilyFileExporterManager
    {
        public List<string> ErrorLog { get; private set; }
        public List<string> SkippedLog { get; private set; }
        public List<string> SuccessLog { get; private set; }
        public int OverwrittenCount { get; set; }

        public FamilyFileExporterManager()
        {
            ErrorLog = new List<string>();
            SkippedLog = new List<string>();
            SuccessLog = new List<string>();
        }

        public string SanitizeFileName(string name)
        {
            if (string.IsNullOrWhiteSpace(name)) name = "Family";
            string invalidChars = Regex.Escape(new string(Path.GetInvalidFileNameChars()));
            string invalidRegStr = string.Format(@"([{0}]*\.+$)|([{0}]+)", invalidChars);
            string safe = Regex.Replace(name, invalidRegStr, "_");
            
            safe = safe.TrimEnd('.', ' ');
            if (string.IsNullOrWhiteSpace(safe)) safe = "Family";
            
            string[] reserved = { "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9" };
            if (System.Linq.Enumerable.Any(reserved, r => string.Equals(safe, r, StringComparison.OrdinalIgnoreCase)))
            {
                safe += "_";
            }
            
            return safe;
        }
    }
}