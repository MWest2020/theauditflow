"""Shared checks for DOCX and XLSX: zip limits before parsing, XML without a DTD, core properties."""

from __future__ import annotations

import io
import zipfile
from xml.etree.ElementTree import Element

from defusedxml import ElementTree

from theauditflow.extract import MAX_ZIP_ENTRIES, MAX_ZIP_EXPANDED, TooLarge, parse_date

NS = {
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
    "dc": "http://purl.org/dc/elements/1.1/",
    "dcterms": "http://purl.org/dc/terms/",
}


def open_zip(data: bytes) -> zipfile.ZipFile:
    z = zipfile.ZipFile(io.BytesIO(data))
    infos = z.infolist()
    if len(infos) > MAX_ZIP_ENTRIES:
        raise TooLarge(f"{len(infos)} entries in the archive")
    if sum(i.file_size for i in infos) > MAX_ZIP_EXPANDED:
        raise TooLarge("archive expands beyond the limit")
    return z


def read_xml(z: zipfile.ZipFile, name: str) -> Element:
    # defusedxml refuses DTDs, entity expansion and external references.
    return ElementTree.fromstring(z.read(name), forbid_dtd=True)


def core_properties(z: zipfile.ZipFile) -> dict[str, str]:
    if "docProps/core.xml" not in z.namelist():
        return {}
    root = read_xml(z, "docProps/core.xml")
    out: dict[str, str] = {}
    author = root.findtext("dc:creator", namespaces=NS) or root.findtext("cp:lastModifiedBy", namespaces=NS)
    if author:
        out["author"] = author
    modified = parse_date(root.findtext("dcterms:modified", namespaces=NS))
    if modified:
        out["modified"] = modified
    return out
