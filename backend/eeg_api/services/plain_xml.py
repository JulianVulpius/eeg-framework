import xml.etree.ElementTree as ET


class _PlainTree(ET.TreeBuilder):

    def doctype(self, name, public_id, system_id):
        raise ET.ParseError('DOCTYPE')


def parse_plain_xml(data):
    return ET.fromstring(data, parser=ET.XMLParser(target=_PlainTree()))
