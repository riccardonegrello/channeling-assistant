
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
            full_id = entry.findtext("atom:id", default="", namespaces=ns).split("/")[-1]
            base_id = full_id.partition("v")[0]

            cat_tag = entry.find("arxiv:primary_category", ns)
            pdf_tag = entry.find("atom:link[@title='pdf']", ns)

            archivio[base_id] = {
                "id": full_id,
                "title": " ".join(entry.findtext("atom:title", default="", namespaces=ns).split()),
                "authors": [a.findtext("atom:name", default="", namespaces=ns) for a in entry.findall("atom:author", ns)],
                "abstract": " ".join(entry.findtext("atom:summary", default="", namespaces=ns).split()),
                "published": entry.findtext("atom:published", default="", namespaces=ns)[:10],
                "category": cat_tag.attrib["term"] if cat_tag is not None else None,
                "journal": entry.findtext("arxiv:journal_ref", default=None, namespaces=ns),
                "doi": entry.findtext("arxiv:doi", default=None, namespaces=ns),
                "pdf_url": pdf_tag.attrib["href"] if pdf_tag is not None else None,
            }

    path.write_text(json.dumps(archivio, indent=2, ensure_ascii=False), encoding="utf-8")