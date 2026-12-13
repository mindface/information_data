import difflib

DOI_RE = re.compile(r"10\.\d{4,9}/\S+")
KEYWORD_ROWS = 3          # キーワード1つにつき、上位何件のDOIを候補にするか

def parse_inputs(path):
    """カンマ・読点・セミコロン・改行で区切る。#で始まる行はコメント。"""
    text = open(path, encoding="utf-8").read()
    lines = [l for l in text.splitlines() if not l.strip().startswith("#")]
    tokens = re.split(r"[,，、;\n]", "\n".join(lines))
    items = []
    for t in (x.strip().strip('"\'') for x in tokens):
        if not t:
            continue
        d = norm(t)
        items.append(("doi", d) if DOI_RE.fullmatch(d) else ("keyword", t))
    return items

def search_crossref(query, rows=KEYWORD_ROWS):
    """キーワード → DOI候補。見つかった論文は推定として記録する。"""
    r = requests.get("https://api.crossref.org/works",
                     params={"query.bibliographic": query, "rows": rows,
                             "select": "DOI,title", "mailto": EMAIL},
                     headers=UA, timeout=30)
    r.raise_for_status()
    out = []
    for it in r.json()["message"]["items"]:
        title = (it.get("title") or [""])[0]
        score = difflib.SequenceMatcher(None, query.lower(), title.lower()).ratio()
        out.append({"doi": norm(it["DOI"]), "title": title, "title_similarity": round(score, 2)})
    return out

def main(path):
    m = load_manifest()
    todo = []                                   # (doi, 見つけた方法, 元の入力)
    for kind, val in parse_inputs(path):
        if kind == "doi":
            todo.append((val, "doi_given", val))
        else:
            try:
                for c in search_crossref(val):
                    todo.append((c["doi"], f"keyword_search(sim={c['title_similarity']})", val))
                time.sleep(0.3)
            except Exception as e:
                m.setdefault("unresolved", []).append({"query": val, "reason": str(e)})
    for doi, how, src in todo:
        old = m["items"].get(doi)
        if old and old["status"] != "error":
            old.setdefault("found_by", [])
            if {"how": how, "query": src} not in old["found_by"]:
                old["found_by"].append({"how": how, "query": src})
            continue
        rec = process(doi)
        rec["found_by"] = [{"how": how, "query": src}]
        m["items"][doi] = rec
        save_manifest(m)
        print(doi, rec["status"], rec.get("reason", ""))
        time.sleep(0.5)
    save_manifest(m)

if __name__ == "__main__":
    main(sys.argv[1])        # 例: python fetch_papers.py inputs.txt
t
