using Autodesk.Revit.DB;

namespace MTC_1ClickPlot
{
    public static class Config
    {
        // [USER CONFIG] Review these values when printer, temp folder, or Revit parameter standards change.
        public static readonly string[] DEFAULT_EXCLUSIONS = { "Revision Clouds", "Revision Cloud Tags" };
        public static readonly Color BLACK_COLOR = new Color(0, 0, 0);
        // [DEPENDENCY] The printer name must match Windows exactly.
        public static readonly string TARGET_PRINTER = "PDF24";
        // [PATH] PDF24 Auto-Save must use the same folder.
        public static readonly string TEMP_PDF_FOLDER = GetPDF24AutoSaveDirectory();
        // [USER CONFIG] Sheet number is the standard final PDF file name source.
        public static readonly string TARGET_PARAM_NAME = "Sheet Number";

        private static string GetPDF24AutoSaveDirectory()
        {
            try
            {
                using (var key = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(@"SOFTWARE\PDFPrint\Services\PDF"))
                {
                    if (key != null)
                    {
                        var value = key.GetValue("AutoSaveDir");
                        if (value != null && !string.IsNullOrWhiteSpace(value.ToString()))
                        {
                            return value.ToString();
                        }
                    }
                }
            }
            catch { }
            
            return @"C:\Revit_PDF_Temp";
        }
    }
}
