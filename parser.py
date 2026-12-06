
# q = "2405.11302"
from pathlib import Path
import json
import urllib.request
import xml.etree.ElementTree as ET

def parse_arxiv(article_ids: str, output_file: str = "arxiv_info_paper.json"):
    url = "https://export.arxiv.org/api/query?id_list=" + article_ids
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PaperVault/1.0 (tua_email@esempio.it)"}
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        xml = resp.read().decode("utf-8")

    root = ET.fromstring(xml)
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "arxiv": "http://arxiv.org/schemas/atom",
    }

    path = Path(output_file)

    if path.exists() and path.stat().st_size > 0:
        archivio = json.loads(path.read_text(encoding="utf-8"))
    else:
        archivio = {}

    for entry in root.findall("atom:entry", ns):
        full_id = entry.find("atom:id", ns).text.split("/")[-1]
        base_id = full_id.partition("v")[0]
        doi_tag = entry.find("arxiv:doi", ns)
        journal_tag = entry.find("arxiv:journal_ref", ns)

        archivio[base_id] = {
            "id": full_id,
            "title": " ".join(entry.find("atom:title", ns).text.split()),
            "authors": [a.find("atom:name", ns).text for a in entry.findall("atom:author", ns)],
            "abstract": " ".join(entry.find("atom:summary", ns).text.split()),
            "published": entry.find("atom:published", ns).text[:10],
            "category": entry.find("arxiv:primary_category", ns).attrib["term"],
            "journal": journal_tag.text if journal_tag is not None else None,
            "doi": doi_tag.text if doi_tag is not None else None,
            "pdf_url": entry.find("atom:link[@title='pdf']", ns).attrib["href"],
        }

    path.write_text(json.dumps(archivio, indent=2, ensure_ascii=False), encoding="utf-8")