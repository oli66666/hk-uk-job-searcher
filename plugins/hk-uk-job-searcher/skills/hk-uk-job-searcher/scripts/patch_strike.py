#!/usr/bin/env python3
"""Finalize native strike-through and plain table styling."""
import argparse
import os
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET

URI = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
NS = {'s': URI}
ET.register_namespace('', URI)


def patch(path):
    path = Path(path)
    with zipfile.ZipFile(path) as z:
        entries = {info.filename: (info, z.read(info.filename)) for info in z.infolist()}
    styles = ET.fromstring(entries['xl/styles.xml'][1])
    dxfs = styles.find('s:dxfs', NS)
    count = 0
    # Row-band toggle is not exposed by the documented authoring API.
    # Keep the generated table/filter structure and disable native stripes.
    for name, (info, raw) in list(entries.items()):
        if name.startswith('xl/tables/') and name.endswith('.xml'):
            table = ET.fromstring(raw)
            style = table.find('s:tableStyleInfo', NS)
            if style is not None:
                style.set('showRowStripes', '0')
                style.set('showColumnStripes', '0')
                entries[name] = (info, ET.tostring(table, encoding='utf-8', xml_declaration=True))
    for name, (_, raw) in entries.items():
        if not name.startswith('xl/worksheets/sheet') or not name.endswith('.xml'):
            continue
        tree = ET.fromstring(raw)
        for rule in tree.findall('s:conditionalFormatting/s:cfRule', NS):
            expr = rule.findtext('s:formula', default='', namespaces=NS)
            if expr.lstrip('=') not in {'$K7="不予考虑"', '$K7="Decline"'} or 'dxfId' not in rule.attrib:
                continue
            dxf = dxfs[int(rule.attrib['dxfId'])]
            font = dxf.find('s:font', NS)
            if font is None:
                font = ET.SubElement(dxf, '{' + URI + '}font')
            if font.find('s:strike', NS) is None:
                ET.SubElement(font, '{' + URI + '}strike', {'val': '1'})
            count += 1
    if not count:
        raise ValueError('No matching decline conditional formatting found')
    info, _ = entries['xl/styles.xml']
    entries['xl/styles.xml'] = (info, ET.tostring(styles, encoding='utf-8', xml_declaration=True))
    tmp = path.with_suffix('.tmp.xlsx')
    with zipfile.ZipFile(tmp, 'w') as z:
        for info, raw in entries.values():
            z.writestr(info, raw)
    os.replace(tmp, path)
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xlsx')
    args = parser.parse_args()
    print({'strike_rules': patch(args.xlsx)})
