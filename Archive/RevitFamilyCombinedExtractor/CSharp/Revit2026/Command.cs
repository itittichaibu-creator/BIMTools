using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using RevitFamilyCombinedExtractor.Managers;
using RevitFamilyCombinedExtractor.UI;

namespace RevitFamilyCombinedExtractor
{
    [Transaction(TransactionMode.Manual)]
    public class Command : IExternalCommand
    {
        public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
        {
            try
            {
                UIApplication uiapp = commandData.Application;
                Document doc = uiapp.ActiveUIDocument?.Document;

                if (doc == null)
                {
                    TaskDialog.Show("Error", "Please open a project first.");
                    return Result.Failed;
                }

                // Show Mode Selection Window
                SelectModeWindow modeWindow = new SelectModeWindow();
                new WindowInteropHelper(modeWindow).Owner = uiapp.MainWindowHandle;
                
                if (modeWindow.ShowDialog() != true)
                    return Result.Cancelled;

                int mode = modeWindow.SelectedMode;
                bool include2D = modeWindow.Include2D;
                bool extractImage = modeWindow.ExtractImage;
                bool extractParam = modeWindow.ExtractParam;

                List<string> displayItems = new List<string>();
                List<Family> activeFamilies = new List<Family>();
                string selectedFolder = "";
                List<string> selectedFilePaths = new List<string>(); // For Mode 4

                if (mode == 1 || mode == 2) // Active Project
                {
                    FilteredElementCollector collector = new FilteredElementCollector(doc).OfClass(typeof(Family));
                    foreach (Family fam in collector)
                    {
                        if (fam.IsEditable)
                        {
                            string catName = fam.FamilyCategory != null ? fam.FamilyCategory.Name : "Unknown";
                            bool is2D = catName.IndexOf("Profile", StringComparison.OrdinalIgnoreCase) >= 0 || 
                                        catName.IndexOf("Detail", StringComparison.OrdinalIgnoreCase) >= 0 || 
                                        catName.IndexOf("Annotation", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        catName.IndexOf("Tag", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        catName.IndexOf("Title Block", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        catName.IndexOf("Symbol", StringComparison.OrdinalIgnoreCase) >= 0;
                            
                            if (is2D && !include2D) continue; // Skip 2D families if include2D is false
                            
                            activeFamilies.Add(fam);

                            if (mode == 1) // Group by Family Name
                            {
                                string dName = $"[{catName}] {fam.Name}";
                                if (!displayItems.Contains(dName)) displayItems.Add(dName);
                            }
                            else // Group by Category
                            {
                                if (!displayItems.Contains(catName)) displayItems.Add(catName);
                            }
                        }
                    }
                    displayItems.Sort();
                }
                else if (mode == 3) // External Folder
                {
                    using (var fbd = new System.Windows.Forms.FolderBrowserDialog())
                    {
                        if (fbd.ShowDialog() == System.Windows.Forms.DialogResult.OK)
                        {
                            selectedFolder = fbd.SelectedPath;
                            var files = Directory.GetFiles(selectedFolder, "*.rfa", SearchOption.AllDirectories);
                            foreach (var file in files)
                            {
                                displayItems.Add(Path.GetFileName(file));
                            }
                            displayItems.Sort();
                        }
                        else return Result.Cancelled;
                    }
                }
                else if (mode == 4) // Single/Multiple Files
                {
                    using (var ofd = new System.Windows.Forms.OpenFileDialog())
                    {
                        ofd.Filter = "Revit Family Files (*.rfa)|*.rfa";
                        ofd.Multiselect = true;
                        ofd.Title = "Select Revit Families";
                        if (ofd.ShowDialog() == System.Windows.Forms.DialogResult.OK)
                        {
                            selectedFilePaths = ofd.FileNames.ToList();
                            // Skip ListWindow for Mode 4, same as Python
                            displayItems = selectedFilePaths.Select(Path.GetFileName).ToList(); 
                        }
                        else return Result.Cancelled;
                    }
                }

                if (displayItems.Count == 0)
                {
                    TaskDialog.Show("Error", "No valid families found.");
                    return Result.Failed;
                }

                List<string> selectedTargets = new List<string>();

                if (mode == 3 || mode == 4)
                {
                    selectedTargets = displayItems; // Already selected implicitly by FolderBrowserDialog or OpenFileDialog
                }
                else
                {
                    string title = mode == 1 ? "Select Family" : (mode == 2 ? "Select Category" : "Select Items");
                    string header = mode == 1 ? "1. เลือก Family ที่ต้องการ:" : (mode == 2 ? "1. เลือก Category ที่ต้องการ:" : "1. เลือกรายการที่ต้องการ:");
                    FamilyListWindow listWindow = new FamilyListWindow(displayItems, title, header);
                    new WindowInteropHelper(listWindow).Owner = uiapp.MainWindowHandle;
                    
                    if (listWindow.ShowDialog() != true)
                        return Result.Cancelled;

                    selectedTargets = listWindow.SelectedItemsList;
                }

                if (selectedTargets.Count == 0) return Result.Cancelled;

                // --- Extraction Loop ---
                RevitExtractorManager extractor = new RevitExtractorManager(uiapp, doc);
                List<FamilyData> allData = new List<FamilyData>();

                if (mode == 1 || mode == 2) // Extract from Active Project
                {
                    foreach (Family fam in activeFamilies)
                    {
                        string catName = fam.FamilyCategory != null ? fam.FamilyCategory.Name : "Unknown";
                        string dName = $"[{catName}] {fam.Name}";
                        bool isTarget = (mode == 1) ? selectedTargets.Contains(dName) : selectedTargets.Contains(catName);

                        if (isTarget)
                        {
                            try
                            {
                                Document famDoc = doc.EditFamily(fam);
                                var dict = extractor.ExtractDataFromFamily(famDoc, fam.Name, catName, "Active Project", extractImage, extractParam, true);
                                allData.Add(MapToFamilyData(dict));
                                famDoc.Close(false);
                            }
                            catch (Exception e)
                            {
                                extractor.ErrorLog.Add($"Failed to process {fam.Name}: {e.Message}");
                            }
                        }
                    }
                }
                else if (mode == 3 || mode == 4) // Extract from External Files
                {
                    List<string> targetPaths = new List<string>();
                    if (mode == 3)
                    {
                        var files = Directory.GetFiles(selectedFolder, "*.rfa", SearchOption.AllDirectories);
                        targetPaths = files.Where(f => selectedTargets.Contains(Path.GetFileName(f))).ToList();
                    }
                    else
                    {
                        targetPaths = selectedFilePaths;
                    }

                    foreach (string path in targetPaths)
                    {
                        try
                        {
                            Document famDoc = uiapp.Application.OpenDocumentFile(path);
                            string famName = Path.GetFileNameWithoutExtension(path);
                            string catName = extractor.GetFamilyCategoryName(famDoc);
                            
                            bool is2D = catName.IndexOf("Profile", StringComparison.OrdinalIgnoreCase) >= 0 || 
                                        catName.IndexOf("Detail", StringComparison.OrdinalIgnoreCase) >= 0 || 
                                        catName.IndexOf("Annotation", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        catName.IndexOf("Tag", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        catName.IndexOf("Title Block", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                        catName.IndexOf("Symbol", StringComparison.OrdinalIgnoreCase) >= 0;
                            if (!include2D && is2D)
                            {
                                famDoc.Close(false);
                                continue;
                            }

                            // Mode 3/4 extracts only Default type (allTypes = false)
                            var dict = extractor.ExtractDataFromFamily(famDoc, famName, catName, path, extractImage, extractParam, false);
                            allData.Add(MapToFamilyData(dict));
                            famDoc.Close(false);
                        }
                        catch (Exception e)
                        {
                            extractor.ErrorLog.Add($"Failed to process {Path.GetFileName(path)}: {e.Message}");
                        }
                    }
                }

                if (allData.Count == 0)
                {
                    TaskDialog.Show("Result", "No data was extracted.");
                    return Result.Failed;
                }

                // --- Save Excel ---
                string outPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), $"RevitFamilyExtraction_Mode{mode}_{DateTime.Now:yyyyMMdd_HHmm}.xlsx");
                
                Microsoft.Win32.SaveFileDialog saveFileDialog = new Microsoft.Win32.SaveFileDialog
                {
                    Filter = "Excel Files (*.xlsx)|*.xlsx",
                    FileName = $"RevitFamilyExtraction_Mode{mode}_{DateTime.Now:yyyyMMdd_HHmm}.xlsx",
                    Title = "Save Exported Data",
                    InitialDirectory = Environment.GetFolderPath(Environment.SpecialFolder.Desktop)
                };

                if (saveFileDialog.ShowDialog() == true)
                {
                    outPath = saveFileDialog.FileName;
                }
                else
                {
                    return Result.Cancelled;
                }

                ExcelManager excelManager = new ExcelManager();
                if (mode == 3 || mode == 4)
                    excelManager.BuildUnifiedTable(allData, outPath);
                else
                    excelManager.BuildGroupedTable(allData, outPath);

                string msg = $"Extraction completed!\nSaved to:\n{outPath}";
                if (extractor.ErrorLog.Count > 0)
                {
                    msg += $"\n\nWarnings/Errors ({extractor.ErrorLog.Count}):\n" + string.Join("\n", extractor.ErrorLog.Take(5));
                    if (extractor.ErrorLog.Count > 5) msg += "\n...";
                }

                TaskDialog.Show("Success", msg);

                return Result.Succeeded;
            }
            catch (Exception ex)
            {
                message = ex.Message;
                return Result.Failed;
            }
        }

        private FamilyData MapToFamilyData(Dictionary<string, object> dict)
        {
            return new FamilyData
            {
                FamilyName = dict["Family Name"] as string,
                Category = dict["Category"] as string,
                SourcePath = dict["Source Path"] as string,
                ImagePath = dict["Image Path"] as string,
                ParamNames = dict["Param Names"] as List<string>,
                Types = dict["Types"] as List<Dictionary<string, string>>
            };
        }
    }
}
