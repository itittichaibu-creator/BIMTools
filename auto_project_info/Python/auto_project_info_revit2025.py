# -*- coding: utf-8 -*-
"""
Auto Project Info for Revit 2025 / Dynamo CPython3.

IN[0] = Excel .xlsx file path
IN[1] = worksheet name, for example "Eng name"

The workbook is read directly with Python's ZIP/XML standard libraries. This
avoids the Data.OpenXMLImportExcel node, which can fail on some valid workbooks.
"""

import clr
import os
import zipfile
import xml.etree.ElementTree as ET

clr.AddReference("RevitAPI")
from Autodesk.Revit.DB import StorageType

clr.AddReference("RevitServices")
from RevitServices.Persistence import DocumentManager
from RevitServices.Transactions import TransactionManager


MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def column_index(cell_reference):
    """Convert an Excel reference such as D4 to a zero-based column index."""
    letters = "".join(char for char in cell_reference if char.isalpha()).upper()
    result = 0
    for char in letters:
        result = result * 26 + (ord(char) - ord("A") + 1)
    return result - 1


def read_shared_strings(archive):
    path = "xl/sharedStrings.xml"
    if path not in archive.namelist():
        return []
    root = ET.fromstring(archive.read(path))
    values = []
    for item in root.findall("{%s}si" % MAIN_NS):
        values.append("".join(node.text or "" for node in item.iter("{%s}t" % MAIN_NS)))
    return values


def resolve_worksheet_path(archive, sheet_name):
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    relationship_id = None
    for sheet in workbook.findall(".//{%s}sheet" % MAIN_NS):
        if sheet.get("name") == sheet_name:
            relationship_id = sheet.get("{%s}id" % REL_NS)
            break
    if not relationship_id:
        available = [sheet.get("name") for sheet in workbook.findall(".//{%s}sheet" % MAIN_NS)]
        raise ValueError("ไม่พบ Sheet '{}'. Sheet ที่มี: {}".format(sheet_name, ", ".join(available)))

    relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for relationship in relationships.findall("{%s}Relationship" % PACKAGE_REL_NS):
        if relationship.get("Id") == relationship_id:
            target = relationship.get("Target", "").replace("\\", "/")
            if target.startswith("/"):
                return target.lstrip("/")
            while target.startswith("../"):
                target = target[3:]
            return "xl/" + target.lstrip("/")
    raise ValueError("ไม่พบ Worksheet relationship สำหรับ Sheet '{}'".format(sheet_name))


def cell_value(cell, shared_strings):
    cell_type = cell.get("t")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.iter("{%s}t" % MAIN_NS))

    value_node = cell.find("{%s}v" % MAIN_NS)
    if value_node is None or value_node.text is None:
        return ""
    raw_value = value_node.text

    if cell_type == "s":
        index = int(raw_value)
        return shared_strings[index] if index < len(shared_strings) else ""
    if cell_type == "b":
        return raw_value == "1"
    return raw_value


def read_openxml_excel(file_path, sheet_name):
    if not os.path.isfile(file_path):
        raise ValueError("ไม่พบไฟล์ Excel: {}".format(file_path))
    if not file_path.lower().endswith(".xlsx"):
        raise ValueError("รองรับเฉพาะไฟล์ .xlsx")

    with zipfile.ZipFile(file_path, "r") as archive:
        shared_strings = read_shared_strings(archive)
        worksheet_path = resolve_worksheet_path(archive, sheet_name)
        worksheet = ET.fromstring(archive.read(worksheet_path))

        rows = []
        for row in worksheet.findall(".//{%s}row" % MAIN_NS):
            values = []
            for cell in row.findall("{%s}c" % MAIN_NS):
                index = column_index(cell.get("r", "A1"))
                while len(values) <= index:
                    values.append("")
                values[index] = cell_value(cell, shared_strings)
            rows.append(values)
        return rows


def set_text_parameter(parameter, value):
    if parameter is None or parameter.IsReadOnly:
        return False
    if parameter.StorageType != StorageType.String:
        return False
    parameter.Set("" if value is None else str(value).strip())
    return True


file_path = str(IN[0] or "").strip()
sheet_name = str(IN[1] or "").strip()
doc = DocumentManager.Instance.CurrentDBDocument
project_info = doc.ProjectInformation

try:
    excel_data = read_openxml_excel(file_path, sheet_name)
    results = []
    missing = []
    TransactionManager.Instance.EnsureInTransaction(doc)
    try:
        # [USER CONFIG] Excel row 4 is index 3; columns A/C/D are indexes 0/2/3.
        for row_data in excel_data[3:]:
            if len(row_data) < 4:
                continue
            param_name = str(row_data[0] or "").strip()
            license_id = row_data[2]
            thai_name = row_data[3]
            if not param_name:
                continue

            person_ok = set_text_parameter(project_info.LookupParameter(param_name), thai_name)
            license_name = "{} License No.".format(param_name)
            license_ok = set_text_parameter(project_info.LookupParameter(license_name), license_id)
            if person_ok or license_ok:
                results.append("Updated: {}".format(param_name))
            else:
                missing.append(param_name)
    finally:
        TransactionManager.Instance.TransactionTaskDone()

    OUT = {
        "status": "Done",
        "updated": results,
        "missing_parameters": missing,
        "rows_read": len(excel_data),
        "sheet": sheet_name,
    }
except Exception as error:
    OUT = {"status": "Error", "message": str(error)}
