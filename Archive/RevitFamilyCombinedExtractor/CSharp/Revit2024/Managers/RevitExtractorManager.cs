using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;

namespace RevitFamilyCombinedExtractor.Managers
{
    public class RevitExtractorManager
    {
        private UIApplication _app;
        private Document _currentDoc;
        public List<string> ErrorLog { get; private set; }

        public RevitExtractorManager(UIApplication app, Document currentDoc)
        {
            _app = app;
            _currentDoc = currentDoc;
            ErrorLog = new List<string>();
            
            string tempDir = Path.Combine(Path.GetTempPath(), "RevitFamilyCombinedExports");
            if (!Directory.Exists(tempDir))
            {
                Directory.CreateDirectory(tempDir);
            }
        }

        public string GetActiveProjectPath()
        {
            try
            {
                if (!string.IsNullOrEmpty(_currentDoc.PathName))
                    return _currentDoc.PathName;
            }
            catch { }
            try
            {
                if (!string.IsNullOrEmpty(_currentDoc.Title))
                    return _currentDoc.Title;
            }
            catch { }
            return "Active Project";
        }

        public string GetFamilyCategoryName(Document famDoc)
        {
            try
            {
                if (famDoc.IsFamilyDocument)
                {
                    Family ownerFam = famDoc.OwnerFamily;
                    if (ownerFam != null && ownerFam.FamilyCategory != null)
                    {
                        return ownerFam.FamilyCategory.Name;
                    }
                }
            }
            catch { }
            return "Unknown Category";
        }

        public string Extract3DImage(Document famDoc, string baseName)
        {
            using (Transaction t = new Transaction(famDoc, "Create Clean 3D View"))
            {
                t.Start();

                var viewFamilyTypes = new FilteredElementCollector(famDoc)
                    .OfClass(typeof(ViewFamilyType))
                    .Cast<ViewFamilyType>();

                ElementId vftId = null;
                foreach (var vft in viewFamilyTypes)
                {
                    if (vft.ViewFamily == ViewFamily.ThreeDimensional)
                    {
                        vftId = vft.Id;
                        break;
                    }
                }

                if (vftId == null)
                {
                    t.RollBack();
                    ErrorLog.Add($"{baseName}: No 3D ViewFamilyType found");
                    return null;
                }

                View3D view3d = null;
                try
                {
                    view3d = View3D.CreateIsometric(famDoc, vftId);
                    view3d.Name = "Clean_Export_" + DateTime.Now.Ticks;
                    famDoc.Regenerate();
                }
                catch (Exception e)
                {
                    t.RollBack();
                    if (!e.Message.Contains("3D view creation is not allowed"))
                    {
                        ErrorLog.Add($"{baseName}: Failed to create new 3D view - {e.Message}");
                    }
                    return null;
                }

                try { view3d.DetailLevel = ViewDetailLevel.Fine; } catch { }
                try { view3d.DisplayStyle = DisplayStyle.Shading; } catch { }
                try { view3d.Scale = 5; } catch { }
                try { view3d.AreAnnotationCategoriesHidden = true; } catch { }
                try { view3d.AreAnalyticalModelCategoriesHidden = true; } catch { }
                try { view3d.AreImportCategoriesHidden = true; } catch { }
                try { view3d.CropBoxActive = false; } catch { }
                try { view3d.IsSectionBoxActive = false; } catch { }

                string[] catNames = { "OST_Lines", "OST_ReferenceLines", "OST_ReferencePlanes", "OST_CLines", "OST_Levels", "OST_ConnectorElem", "OST_ModelText", "OST_GenericAnnotation", "OST_TextNotes", "OST_Dimensions" };
                foreach (string catName in catNames)
                {
                    if (Enum.TryParse(catName, out BuiltInCategory bCat))
                    {
                        try
                        {
                            Category cat = Category.GetCategory(famDoc, bCat);
                            if (cat != null) view3d.SetCategoryHidden(cat.Id, true);
                        }
                        catch { }
                    }
                }

                try
                {
                    XYZ eye = new XYZ(1, -1, 1);
                    XYZ up = new XYZ(0, 0, 1);
                    XYZ forward = new XYZ(-1, 1, -1);
                    view3d.SetOrientation(new ViewOrientation3D(eye, up, forward));
                }
                catch { }

                try
                {
                    famDoc.Regenerate();
                    t.Commit();
                }
                catch (Exception e)
                {
                    t.RollBack();
                    ErrorLog.Add($"{baseName}: Transaction commit failed - {e.Message}");
                    return null;
                }

                if (view3d == null || !view3d.IsValidObject) return null;

                string uniqueId = DateTime.Now.Ticks.ToString();
                string prefixSearch = "img_" + uniqueId;
                string tempDir = Path.Combine(Path.GetTempPath(), "RevitFamilyCombinedExports");
                string imgPrefix = Path.Combine(tempDir, prefixSearch);

                ImageExportOptions options = new ImageExportOptions();
                options.ExportRange = ExportRange.SetOfViews;
                options.SetViewsAndSheets(new List<ElementId> { view3d.Id });
                options.FilePath = imgPrefix;
                options.FitDirection = FitDirectionType.Horizontal;
                options.HLRandWFViewsFileType = ImageFileType.PNG;
                options.ShadowViewsFileType = ImageFileType.PNG;
                options.ImageResolution = ImageResolution.DPI_150;
                options.PixelSize = 512;

                famDoc.ExportImage(options);

                string actualImgPath = null;
                foreach (string file in Directory.GetFiles(tempDir, prefixSearch + "*"))
                {
                    actualImgPath = file;
                    break;
                }

                if (actualImgPath == null)
                {
                    ErrorLog.Add($"{baseName}: ExportImage produced no file");
                }

                return actualImgPath;
            }
        }

        public string GetParamValue(FamilyType famType, FamilyParameter param)
        {
            string val = "";
            if (famType != null && famType.HasValue(param))
            {
                StorageType storageType = param.StorageType;
                string valString = null;
                try { valString = famType.AsValueString(param); } catch { }

                if (!string.IsNullOrEmpty(valString)) val = valString;
                else
                {
                    if (storageType == StorageType.Double)
                    {
                        var dVal = famType.AsDouble(param);
                        if (dVal.HasValue) val = dVal.Value.ToString();
                    }
                    else if (storageType == StorageType.Integer)
                    {
                        var iVal = famType.AsInteger(param);
                        if (iVal.HasValue) val = iVal.Value.ToString();
                    }
                    else if (storageType == StorageType.String)
                        val = famType.AsString(param);
                    else if (storageType == StorageType.ElementId)
                    {
                        var idVal = famType.AsElementId(param);
                        val = idVal.IntegerValue.ToString();
                    }
                }
            }
            return val;
        }

        public Dictionary<string, object> ExtractDataFromFamily(Document famDoc, string famName, string catName, string fileDir, bool extract3D, bool extractParam, bool allTypes = true)
        {
            var result = new Dictionary<string, object>
            {
                { "Family Name", famName },
                { "Category", catName },
                { "Source Path", fileDir },
                { "Image Path", null },
                { "Types", new List<Dictionary<string, string>>() },
                { "Param Names", new List<string>() }
            };

            if (extract3D)
            {
                result["Image Path"] = Extract3DImage(famDoc, famName);
            }

            if (extractParam)
            {
                FamilyManager famManager = famDoc.FamilyManager;
                var typesToProcess = new List<FamilyType>();
                
                if (allTypes)
                {
                    foreach (FamilyType ft in famManager.Types)
                        typesToProcess.Add(ft);
                }
                else
                {
                    if (famManager.CurrentType != null)
                        typesToProcess.Add(famManager.CurrentType);
                }

                List<string> allParamNames = new List<string>();
                var typesList = (List<Dictionary<string, string>>)result["Types"];

                foreach (FamilyType famType in typesToProcess)
                {
                    string typeName = famType != null ? famType.Name : "Default";
                    var typeData = new Dictionary<string, string> { { "Type Name", typeName } };

                    foreach (FamilyParameter param in famManager.Parameters)
                    {
                        string baseParamName = param.Definition.Name;
                        string pType;
                        if (param.IsShared) pType = "Shared";
                        else if (param.Id.IntegerValue < 0) pType = "BuiltIn";
                        else pType = "Family";

                        string paramNameFormatted = $"{baseParamName} [{pType}]";
                        typeData[paramNameFormatted] = GetParamValue(famType, param);

                        if (!allParamNames.Contains(paramNameFormatted))
                        {
                            allParamNames.Add(paramNameFormatted);
                        }
                    }
                    typesList.Add(typeData);
                }
                result["Param Names"] = allParamNames;
            }
            else
            {
                var typesList = (List<Dictionary<string, string>>)result["Types"];
                typesList.Add(new Dictionary<string, string> { { "Type Name", "Default" } });
            }

            return result;
        }
    }
}
