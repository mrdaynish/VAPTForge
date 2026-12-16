"""Register trusted, locally installed report readers here."""
from .xml_reports import read_xml

READERS = {".nessus": read_xml, ".xml": read_xml}
