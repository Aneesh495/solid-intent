"""Produce a small, deterministic 3MF Core package in millimetres."""

from io import BytesIO
from xml.etree import ElementTree as xml
from zipfile import ZipFile, ZIP_STORED, ZipInfo

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
REL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
MODEL = "3D/3dmodel.model"
TYPES = """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>"""
RELATIONSHIPS = f"""<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/{MODEL}" Id="rel0" Type="{REL}"/>
</Relationships>"""


def three_mf(parts):
    model = xml.Element("model", xmlns=CORE, unit="millimeter")
    resources = xml.SubElement(model, "resources")
    build = xml.SubElement(model, "build")
    for i, (vertices, faces) in enumerate(parts, 1):
        obj = xml.SubElement(resources, "object", id=str(i), type="model", name=f"Part {i}")
        mesh = xml.SubElement(obj, "mesh")
        points = xml.SubElement(mesh, "vertices")
        for x, y, z in vertices:
            xml.SubElement(
                points, "vertex", x=f"{x / 1000:.3f}", y=f"{y / 1000:.3f}", z=f"{z / 1000:.3f}"
            )
        triangles = xml.SubElement(mesh, "triangles")
        for a, b, c in faces:
            xml.SubElement(triangles, "triangle", v1=str(a), v2=str(b), v3=str(c))
        xml.SubElement(build, "item", objectid=str(i))
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_STORED) as archive:
        archive.writestr(ZipInfo("[Content_Types].xml"), TYPES)
        archive.writestr(ZipInfo("_rels/.rels"), RELATIONSHIPS)
        archive.writestr(
            ZipInfo(MODEL), xml.tostring(model, encoding="utf-8", xml_declaration=True)
        )
    return output.getvalue()
