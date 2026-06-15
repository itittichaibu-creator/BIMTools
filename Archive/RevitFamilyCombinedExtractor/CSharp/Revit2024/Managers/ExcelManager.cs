using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Drawing;
using OfficeOpenXml;
using OfficeOpenXml.Style;
using OfficeOpenXml.Drawing;

namespace RevitFamilyCombinedExtractor.Managers
{
    public class FamilyData
    {
        public string FamilyName { get; set; }
        public string Category { get; set; }
        public string SourcePath { get; set; }
        public string ImagePath { get; set; }
        public List<string> ParamNames { get; set; } = new List<string>();
        public List<Dictionary<string, string>> Types { get; set; } = new List<Dictionary<string, string>>();
    }

    public class ExcelManager
    {
        public ExcelManager()
        {
            // Set license context for EPPlus 5/6/7
            ExcelPackage.LicenseContext = LicenseContext.NonCommercial;
        }

        private void StyleHeaderCell(ExcelRange cell, string text)
        {
            cell.Value = text;
            cell.Style.Font.Bold = true;
            cell.Style.Font.Color.SetColor(Color.White);
            cell.Style.HorizontalAlignment = ExcelHorizontalAlignment.Center;
            cell.Style.VerticalAlignment = ExcelVerticalAlignment.Center;
            cell.Style.Fill.PatternType = ExcelFillStyle.Solid;

            if (text.Contains("[BuiltIn]"))
                cell.Style.Fill.BackgroundColor.SetColor(Color.FromArgb(51, 51, 153));
            else if (text.Contains("[Family]"))
                cell.Style.Fill.BackgroundColor.SetColor(Color.FromArgb(34, 139, 34));
            else if (text.Contains("[Shared]"))
                cell.Style.Fill.BackgroundColor.SetColor(Color.DarkOrange);
            else
                cell.Style.Fill.BackgroundColor.SetColor(Color.FromArgb(70, 70, 70));
        }

        private void StyleMissingParam(ExcelRange cell)
        {
            cell.Style.Fill.PatternType = ExcelFillStyle.Solid;
            cell.Style.Fill.BackgroundColor.SetColor(ColorTranslator.FromHtml("#F2F2F2"));
            cell.Style.Font.Color.SetColor(ColorTranslator.FromHtml("#FF0000"));
            cell.Value = "-"; // Indicator for missing data
        }

        public void BuildUnifiedTable(List<FamilyData> allData, string outputPath)
        {
            using (var package = new ExcelPackage())
            {
                var worksheet = package.Workbook.Worksheets.Add("Combined Extractor");

                var allParamNames = allData.SelectMany(d => d.ParamNames).Distinct()
                    .OrderBy(p => p.Split(new[] { " [" }, StringSplitOptions.None).Last())
                    .ThenBy(p => p).ToList();

                worksheet.Column(1).Width = 25; // Family Name
                worksheet.Column(2).Width = 35; // 3D Image
                worksheet.Column(3).Width = 20; // Category
                worksheet.Column(4).Width = 50; // Source Path

                var headers = new List<string> { "Family Name", "3D Image", "Category", "Source Path" };
                headers.AddRange(allParamNames);

                for (int i = 0; i < headers.Count; i++)
                {
                    StyleHeaderCell(worksheet.Cells[1, i + 1], headers[i]);
                }

                int row = 2;
                foreach (var data in allData)
                {
                    int startDataRow = row;
                    var types = data.Types;
                    int numTypes = Math.Max(1, types.Count);
                    double minTotalHeight = 160;
                    double rowHeight = Math.Max(20, minTotalHeight / numTypes);

                    foreach (var typeData in types)
                    {
                        worksheet.Row(row).Height = rowHeight;
                        worksheet.Cells[row, 1].Value = data.FamilyName;
                        worksheet.Cells[row, 3].Value = data.Category;
                        worksheet.Cells[row, 4].Value = data.SourcePath;

                        for (int i = 0; i < allParamNames.Count; i++)
                        {
                            var paramName = allParamNames[i];
                            var cell = worksheet.Cells[row, i + 5];
                            if (typeData.ContainsKey(paramName))
                            {
                                cell.Value = typeData[paramName];
                            }
                            else
                            {
                                StyleMissingParam(cell);
                            }
                        }
                        row++;
                    }

                    int endDataRow = row - 1;

                    if (!string.IsNullOrEmpty(data.ImagePath) && File.Exists(data.ImagePath))
                    {
                        var picture = worksheet.Drawings.AddPicture($"img_{Guid.NewGuid()}", new FileInfo(data.ImagePath));
                        // SetPosition(RowIndex, RowOffsetPixels, ColumnIndex, ColumnOffsetPixels)
                        // Indices are 0-based in SetPosition
                        picture.SetPosition(startDataRow - 1, 5, 1, 5); 
                        picture.SetSize(150, 150);
                    }
                    else
                    {
                        worksheet.Cells[startDataRow, 2].Value = "No Image";
                    }

                    if (startDataRow < endDataRow)
                    {
                        worksheet.Cells[startDataRow, 2, endDataRow, 2].Merge = true;
                    }
                }

                worksheet.Cells.AutoFitColumns();
                worksheet.Column(2).Width = 35; // Reset image column width

                var usedRange = worksheet.Cells[1, 1, row - 1, headers.Count];
                usedRange.Style.Border.Top.Style = ExcelBorderStyle.Thin;
                usedRange.Style.Border.Left.Style = ExcelBorderStyle.Thin;
                usedRange.Style.Border.Right.Style = ExcelBorderStyle.Thin;
                usedRange.Style.Border.Bottom.Style = ExcelBorderStyle.Thin;

                package.SaveAs(new FileInfo(outputPath));
            }
        }

        public void BuildGroupedTable(List<FamilyData> allData, string outputPath)
        {
            using (var package = new ExcelPackage())
            {
                var worksheet = package.Workbook.Worksheets.Add("Combined Extractor");

                worksheet.Column(1).Width = 25; // Family Name
                worksheet.Column(2).Width = 25; // Type Name
                worksheet.Column(3).Width = 35; // 3D Image
                worksheet.Column(4).Width = 20; // Category
                worksheet.Column(5).Width = 50; // Source Path

                int row = 1;
                foreach (var data in allData)
                {
                    var paramNames = data.ParamNames
                        .OrderBy(p => p.Split(new[] { " [" }, StringSplitOptions.None).Last())
                        .ThenBy(p => p).ToList();

                    var headers = new List<string> { "Family Name", "Type Name", "3D Image", "Category", "Source Path" };
                    headers.AddRange(paramNames);

                    for (int i = 0; i < headers.Count; i++)
                    {
                        StyleHeaderCell(worksheet.Cells[row, i + 1], headers[i]);
                    }
                    row++;

                    int startDataRow = row;
                    var types = data.Types;
                    int numTypes = Math.Max(1, types.Count);
                    double minTotalHeight = 160;
                    double rowHeight = Math.Max(20, minTotalHeight / numTypes);

                    foreach (var typeData in types)
                    {
                        worksheet.Row(row).Height = rowHeight;
                        worksheet.Cells[row, 1].Value = data.FamilyName;
                        
                        typeData.TryGetValue("Type Name", out var typeName);
                        worksheet.Cells[row, 2].Value = typeName;
                        
                        worksheet.Cells[row, 4].Value = data.Category;
                        worksheet.Cells[row, 5].Value = data.SourcePath;

                        for (int i = 0; i < paramNames.Count; i++)
                        {
                            var paramName = paramNames[i];
                            var cell = worksheet.Cells[row, i + 6];
                            if (typeData.ContainsKey(paramName))
                            {
                                cell.Value = typeData[paramName];
                            }
                            else
                            {
                                StyleMissingParam(cell);
                            }
                        }
                        row++;
                    }

                    int endDataRow = row - 1;

                    if (!string.IsNullOrEmpty(data.ImagePath) && File.Exists(data.ImagePath))
                    {
                        var picture = worksheet.Drawings.AddPicture($"img_{Guid.NewGuid()}", new FileInfo(data.ImagePath));
                        // Column is 0-indexed in EPPlus SetPosition (2 is Col 3 - 3D Image)
                        picture.SetPosition(startDataRow - 1, 5, 2, 5); 
                        picture.SetSize(150, 150);
                    }
                    else
                    {
                        worksheet.Cells[startDataRow, 3].Value = "No Image";
                    }

                    if (startDataRow < endDataRow)
                    {
                        worksheet.Cells[startDataRow, 3, endDataRow, 3].Merge = true;
                    }

                    var blockRange = worksheet.Cells[startDataRow - 1, 1, endDataRow, headers.Count];
                    blockRange.Style.Border.Top.Style = ExcelBorderStyle.Thin;
                    blockRange.Style.Border.Left.Style = ExcelBorderStyle.Thin;
                    blockRange.Style.Border.Right.Style = ExcelBorderStyle.Thin;
                    blockRange.Style.Border.Bottom.Style = ExcelBorderStyle.Thin;

                    row++; // Empty row separator
                }

                worksheet.Cells.AutoFitColumns();
                worksheet.Column(3).Width = 35; // Reset image column width

                package.SaveAs(new FileInfo(outputPath));
            }
        }
    }
}
