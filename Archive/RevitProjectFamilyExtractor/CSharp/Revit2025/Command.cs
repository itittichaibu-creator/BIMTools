using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Windows.Interop;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using RevitProjectFamilyExtractor.Managers;
using RevitProjectFamilyExtractor.UI;

namespace RevitProjectFamilyExtractor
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

                // 1. Select Output Folder
                string selectedFolder = "";
                using (var fbd = new System.Windows.Forms.FolderBrowserDialog())
                {
                    fbd.Description = "Select destination folder to save Family files";
                    if (fbd.ShowDialog() == System.Windows.Forms.DialogResult.OK)
                    {
                        selectedFolder = fbd.SelectedPath;
                    }
                    else
                    {
                        return Result.Cancelled;
                    }
                }

                // Validate Directory
                if (string.IsNullOrEmpty(selectedFolder) || !Directory.Exists(selectedFolder))
                {
                    TaskDialog.Show("Error", "Invalid destination folder.");
                    return Result.Failed;
                }
                
                string activeProjectPath = doc.PathName;
                if (!string.IsNullOrEmpty(activeProjectPath))
                {
                    string activeDir = Path.GetDirectoryName(activeProjectPath);
                    if (activeDir.Equals(selectedFolder, StringComparison.OrdinalIgnoreCase))
                    {
                        TaskDialog.Show("Error", "Cannot save into the active project path directly. Please choose a different folder.");
                        return Result.Failed;
                    }
                }
                
                try 
                {
                    string testFile = Path.Combine(selectedFolder, Guid.NewGuid().ToString("N") + ".tmp");
                    using (FileStream fs = new FileStream(testFile, FileMode.CreateNew, FileAccess.Write))
                    {
                        byte[] info = new System.Text.UTF8Encoding(true).GetBytes("test");
                        fs.Write(info, 0, info.Length);
                    }
                    File.Delete(testFile);
                }
                catch
                {
                    TaskDialog.Show("Error", "No write access to the selected destination folder.");
                    return Result.Failed;
                }


                // 2. Show Mode Selection
                SelectModeWindow modeWindow = new SelectModeWindow();
                new WindowInteropHelper(modeWindow).Owner = uiapp.MainWindowHandle;
                
                if (modeWindow.ShowDialog() != true)
                    return Result.Cancelled;

                int mode = modeWindow.SelectedMode;

                // 3. Collect Families
                List<string> displayItems = new List<string>();
                List<Family> activeFamilies = new List<Family>();

                FilteredElementCollector collector = new FilteredElementCollector(doc).OfClass(typeof(Family));
                foreach (Family fam in collector)
                {
                    if (fam.IsEditable && !fam.IsInPlace)
                    {
                        activeFamilies.Add(fam);
                        string catName = fam.FamilyCategory != null ? fam.FamilyCategory.Name : "Unknown";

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

                if (displayItems.Count == 0)
                {
                    TaskDialog.Show("Error", "No valid editable families found in project.");
                    return Result.Failed;
                }

                // 4. Select Families/Categories
                string title = mode == 1 ? "Select Family" : "Select Category";
                string header = mode == 1 ? "1. เลือก Family ที่ต้องการ:" : "1. เลือก Category ที่ต้องการ:";
                FamilyListWindow listWindow = new FamilyListWindow(displayItems, title, header);
                new WindowInteropHelper(listWindow).Owner = uiapp.MainWindowHandle;
                
                if (listWindow.ShowDialog() != true)
                    return Result.Cancelled;

                List<string> selectedTargets = listWindow.SelectedItemsList;
                if (selectedTargets.Count == 0) return Result.Cancelled;

                RevitExtractorManager manager = new RevitExtractorManager();
                
                // Map targets to actual family elements
                List<Family> familiesToProcess = new List<Family>();
                foreach (Family fam in activeFamilies)
                {
                    string catName = fam.FamilyCategory != null ? fam.FamilyCategory.Name : "Unknown";
                    string dName = $"[{catName}] {fam.Name}";
                    bool isTarget = (mode == 1) ? selectedTargets.Contains(dName) : selectedTargets.Contains(catName);
                    if (isTarget)
                    {
                        familiesToProcess.Add(fam);
                    }
                }

                // Collision Detection Pre-Check
                bool overwriteAll = false;
                bool skipExisting = false;
                List<Family> collidingFamilies = new List<Family>();
                Dictionary<Family, string> familyToPath = new Dictionary<Family, string>();
                HashSet<string> targetPaths = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

                foreach (Family fam in familiesToProcess)
                {
                    string safeName = manager.SanitizeFileName(fam.Name);
                    string baseOutPath = Path.Combine(selectedFolder, safeName);
                    string outPath = baseOutPath + ".rfa";
                    int counter = 1;
                    while (targetPaths.Contains(outPath))
                    {
                        outPath = baseOutPath + "_" + counter + ".rfa";
                        counter++;
                    }
                    targetPaths.Add(outPath);
                    familyToPath[fam] = outPath;

                    if (File.Exists(outPath))
                    {
                        if (!collidingFamilies.Contains(fam))
                            collidingFamilies.Add(fam);
                    }
                }

                if (collidingFamilies.Count > 0)
                {
                    TaskDialog td = new TaskDialog("File Collision Detected");
                    td.MainInstruction = $"{collidingFamilies.Count} files already exist in destination or share same filename.";
                    td.MainContent = "Choose collision policy:";
                    td.AddCommandLink(TaskDialogCommandLinkId.CommandLink1, "Overwrite All");
                    td.AddCommandLink(TaskDialogCommandLinkId.CommandLink2, "Skip Existing");
                    td.AddCommandLink(TaskDialogCommandLinkId.CommandLink3, "Cancel");

                    TaskDialogResult tdRes = td.Show();
                    if (tdRes == TaskDialogResult.CommandLink1)
                    {
                        overwriteAll = true;
                    }
                    else if (tdRes == TaskDialogResult.CommandLink2)
                    {
                        skipExisting = true;
                    }
                    else
                    {
                        return Result.Cancelled;
                    }
                }

                // 5. Extraction Loop
                HashSet<string> savedPathsThisRun = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

                foreach (Family fam in familiesToProcess)
                {
                    string outPath = familyToPath[fam];
                    bool existsBefore = File.Exists(outPath) || savedPathsThisRun.Contains(outPath);

                    if (existsBefore && skipExisting)
                    {
                        manager.SkippedLog.Add(fam.Name);
                        continue;
                    }

                    Document famDoc = null;
                    try
                    {
                        if (!fam.IsEditable || fam.IsInPlace)
                        {
                            manager.SkippedLog.Add($"{fam.Name} (Not editable/In-place)");
                            continue;
                        }

                        famDoc = doc.EditFamily(fam);
                        
                        SaveAsOptions saveOpts = new SaveAsOptions();
                        saveOpts.OverwriteExistingFile = overwriteAll;

                        famDoc.SaveAs(outPath, saveOpts);
                        manager.SuccessLog.Add(fam.Name);
                        savedPathsThisRun.Add(outPath);

                        if (existsBefore && overwriteAll)
                            manager.OverwrittenCount++;
                    }
                    catch (Exception e)
                    {
                        manager.ErrorLog.Add($"Failed to process {fam.Name}: {e.Message}");
                    }
                    finally
                    {
                        if (famDoc != null)
                        {
                            try { famDoc.Close(false); } catch { }
                        }
                    }
                }

                
                // 6. Summary
                string msg = "Extraction Process Finished.\n\n" +
                             "Destination: " + selectedFolder + "\n\n" +
                             "Selected: " + familiesToProcess.Count + "\n" +
                             "Saved: " + manager.SuccessLog.Count + "\n" +
                             "Overwritten: " + manager.OverwrittenCount + "\n" +
                             "Skipped: " + manager.SkippedLog.Count + "\n" +
                             "Failed: " + manager.ErrorLog.Count + "\n";

                if (manager.SkippedLog.Count > 0)
                {
                    msg += "\nSkipped Items:\n" + string.Join("\n", manager.SkippedLog.Take(5));
                    if (manager.SkippedLog.Count > 5) msg += "\n...";
                }

                if (manager.ErrorLog.Count > 0)
                {
                    msg += "\n\nErrors:\n" + string.Join("\n", manager.ErrorLog.Take(5));
                    if (manager.ErrorLog.Count > 5) msg += "\n...";
                }

                TaskDialog.Show("Result Summary", msg);
                return Result.Succeeded;
            }
            catch (Exception ex)
            {
                message = ex.Message;
                return Result.Failed;
            }
        }
    }
}