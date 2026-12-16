#!/usr/bin/env python3
"""Gera public/feed.xml com as últimas mensagens públicas de um Zulip.

Uso: python3 zulip_rss.py [saida.xml]   (só biblioteca padrão)
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime

BASE = "https://categorytheory.zulipchat.com"
N = 200


def fetch():
    query = urllib.parse.urlencode({
        "anchor": "newest", "num_before": N, "num_after": 0,
        "narrow": json.dumps([{"operator": "channels", "operand": "web-public"}]),
    })
    req = urllib.request.Request(f"{BASE}/json/messages?{query}",
                                 headers={"User-Agent": "zulip-rss/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("result") != "success":
        sys.exit(f"Erro do Zulip: {data.get('msg')}")
    return data["messages"]



def clean(s):
    return re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff￾￿]", "", s)


def build(messages):
    rss = ET.Element("rss", version="2.0")
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = "Category Theory Zulip"
    ET.SubElement(ch, "link").text = BASE
    ET.SubElement(ch, "description").text = "Mensagens recentes dos canais públicos"
    for m in sorted(messages, key=lambda m: m["id"], reverse=True):
        stream, topic = m["display_recipient"], m["subject"]
        link = (f"{BASE}/#narrow/channel/{m['stream_id']}/topic/"
                f"{urllib.parse.quote(topic, safe='')}/near/{m['id']}")
        item = ET.SubElement(ch, "item")
        ET.SubElement(item, "title").text = clean(
            f"[{stream}] {topic} — {m['sender_full_name']}")
        ET.SubElement(item, "link").text = link
        ET.SubElement(item, "guid", isPermaLink="false").text = f"{BASE}#{m['id']}"
        ET.SubElement(item, "category").text = clean(stream)
        ET.SubElement(item, "pubDate").text = format_datetime(
            datetime.fromtimestamp(m["timestamp"], timezone.utc))
        body = re.sub(r'(href|src)="/(?!/)', rf'\1="{BASE}/', m["content"])
        ET.SubElement(item, "description").text = clean(body)
    ET.indent(rss)
    return ET.ElementTree(rss)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "public/feed.xml"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    msgs = fetch()
    build(msgs).write(out, encoding="utf-8", xml_declaration=True)
    print(f"{len(msgs)} mensagens -> {out}")
