"""Parse saved report metadata only. Never run commands from reports."""
import re

from defusedxml import ElementTree as ET


def text(node, path):
    return (node.findtext(path) or "").strip()


def read_xml(data):
    # Nmap writes an empty doctype even when there is no DTD content.
    # Ignore only the non-executable element and attribute declarations in Burp exports.
    # Other DTDs and entity declarations still reach the rejecting XML parser.
    header = re.match(rb"(?:\xef\xbb\xbf)?\s*(?:<\?xml[^>]*>\s*)?", data)
    pos = header.end()
    if data.startswith(b"<!DOCTYPE nmaprun>", pos):
        data = data[:pos] + data[pos + len(b"<!DOCTYPE nmaprun>"):]
    elif data.startswith(b"<!DOCTYPE issues", pos):
        end = data.find(b"]>", pos)
        if end >= 0:
            declaration = data[pos:end + 2]
            if re.fullmatch(rb"<!DOCTYPE issues\s*\[(?:\s*<!(?:ELEMENT|ATTLIST)\s+[^<>%&]+>)*\s*\]>", declaration):
                data = data[:pos] + data[end + 2:]
    try:
        root = ET.fromstring(data, forbid_dtd=True)
    except (ET.ParseError, ValueError) as exc:
        raise ValueError("Invalid XML or unsafe declaration") from exc
    count = 0
    if root.tag == "NessusClientData_v2":
        for host in root.iter("ReportHost"):
            for issue in host.findall("ReportItem"):
                count += 1
                yield "Nessus", issue.get("pluginName"), host.get("name"), {
                    "Plugin": issue.get("pluginID"), "Description": text(issue, "synopsis"),
                    "CVE": ", ".join(i.text or "" for i in issue.findall("cve")),
                    "CVSS": text(issue, "cvss3_base_score") or text(issue, "cvss_base_score"),
                    "Remediation": text(issue, "solution")}
    elif root.tag == "issues":
        for issue in root.findall("issue"):
            count += 1
            yield "Burp", text(issue, "name"), text(issue, "host"), {
                "Severity": text(issue, "severity"), "Confidence": text(issue, "confidence"),
                "Reference": text(issue, "serialNumber"), "Remediation": text(issue, "remediationBackground")}
    elif root.tag == "OWASPZAPReport":
        for site in root.iter("site"):
            for issue in site.iter("alertitem"):
                count += 1
                yield "ZAP", text(issue, "alert") or text(issue, "name"), site.get("name"), {
                    "Risk": text(issue, "riskdesc"), "CWE": text(issue, "cweid"),
                    "Remediation": text(issue, "solution")}
    elif root.tag in ("report", "get_reports_response"):
        for issue in root.findall(".//results/result"):
            count += 1
            yield "OpenVAS", text(issue, "name") or text(issue, "nvt/name"), text(issue, "host"), {
                "Severity": text(issue, "severity"), "CVE": text(issue, "nvt/cve"),
                "Remediation": text(issue, "nvt/solution")}
    elif root.tag == "nmaprun":
        for host in root.findall("host"):
            address = host.find("address")
            if address is not None:
                count += 1
                yield "Nmap", "Host inventory", address.get("addr"), {
                    "Status": host.find("status").get("state") if host.find("status") is not None else "Unknown",
                    "Explicit port rows": str(len(host.findall("ports/port")))}
    if not count:
        raise ValueError("No supported observations in this XML report")
