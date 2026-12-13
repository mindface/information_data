# pip install requests pypdf
import os, re, sys, json, time, shutil, hashlib, pathlib, datetime
import requests

EMAIL = os.environ["CONTACT_EMAIL"]
UA = {"User-Agent": f"paper-fetch/0.1 (mailto:{EMAIL})"}

ALLOWED = {"cc0", "cc-by", "cc-by-sa"}      # 無料かつ再利用可と判断するライセンス
MB = 1024 * 1024
LARGE_MB, LARGE_PAGES, HARD_MB = 20, 80, 200  # 大きい判定のしきい値と、取得の上限
LARGE_ACTION = "separate"                   # "separate": raw/large/ に保存 / "link_only": リンクだけ記録

PDF_DIR = pathlib.Path("raw/papers");  PDF_DIR.mkdir(parents=True, exist_ok=True)
LARGE_DIR = pathlib.Path("raw/large"); LARGE_DIR.mkdir(parents=True, exist_ok=True)
MANIFEST = pathlib.Path("manifest.json")

now = lambda: datetime.datetime.now().astimezone().isoformat(timespec="seconds")
norm = lambda d: d.strip().lower().removeprefix("https://doi.org/")
fname = lambda doi: re.sub(r"[^\w.\-]", "_", doi) + ".pdf"

# ---- 1. 無料・再利用可の判定(Unpaywall) ----
def check_open(doi):
    r = requests.get(f"https://api.unpaywall.org/v2/{doi}",
                     params={"email": EMAIL}, headers=UA, timeout=30)
    if r.status_code in (404, 422):
        return {}, "not_found"
    r.raise_for_status()
    d = r.json()
    best = d.get("best_oa_location") or {}
    lic = (best.get("license") or "").lower()
    info = {"is_oa": d.get("is_oa"), "oa_status": d.get("oa_status"),
            "license": lic or None, "pdf_url": best.get("url_for_pdf"),
            "landing_url": best.get("url_for_landing_page"),
            "title": d.get("title"), "journal": d.get("journal_name")}
    if not d.get("is_oa"):          return info, "closed"
    if not best.get("url_for_pdf"): return info, "no_pdf_url"
    if lic not in ALLOWED:          return info, f"license_unclear:{lic or 'none'}"
    return info, "ok"

# ---- 2. サイズ確認とダウンロード(上限超えは中断、PDF以外は保存しない) ----
def probe_size(url):
    try:
        h = requests.head(url, headers=UA, allow_redirects=True, timeout=30)
        return int(h.headers.get("Content-Length", 0))
    except Exception:
        return 0

def download(url, dest):
    h, n, first = hashlib.sha256(), 0, True
    try:
        with requests.get(url, headers=UA, timeout=60, stream=True) as r:
            if r.status_code != 200:
                return None, f"http_{r.status_code}"      # 401/402/403は有料壁の可能性
            with open(dest, "wb") as f:
                for chunk in r.iter_content(1 << 16):
                    if first:
                        if not chunk.startswith(b"%PDF"):
                            raise ValueError("not_pdf")
                        first = False
                    n += len(chunk)
                    if n > HARD_MB * MB:
                        raise ValueError("exceeds_hard_limit")
                    h.update(chunk); f.write(chunk)
        return {"sha256": h.hexdigest(), "size_bytes": n}, "ok"
    except ValueError as e:
        dest.unlink(missing_ok=True); return None, str(e)
    except requests.RequestException as e:
        dest.unlink(missing_ok=True); return None, f"request_error:{type(e).__name__}"

def count_pages(path):
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(path)).pages)
    except Exception:
        return None

# ---- 3. 1件の処理 ----
def process(doi):
    rec = {"doi": doi, "checked_at": now()}
    try:
        info, why = check_open(doi)
        rec.update(info)
        if why != "ok":
            return {**rec, "status": "skipped", "reason": why}

        url = info["pdf_url"]
        size = probe_size(url)
        if size and size > LARGE_MB * MB and LARGE_ACTION == "link_only":
            return {**rec, "status": "large", "reason": "size_before_download",
                    "size_bytes": size, "path": None}

        dest = PDF_DIR / fname(doi)
        meta, why = download(url, dest)
        if not meta:
            return {**rec, "status": "skipped" if why.startswith("http_4") else "error",
                    "reason": why}

        pages = count_pages(dest)
        rec.update(meta, pages=pages)
        large = meta["size_bytes"] > LARGE_MB * MB or (pages or 0) > LARGE_PAGES
        if not large:
            return {**rec, "status": "downloaded", "path": str(dest)}

        if LARGE_ACTION == "separate":
            new = LARGE_DIR / dest.name
            shutil.move(str(dest), new)
            return {**rec, "status": "large", "reason": "size_or_pages", "path": str(new)}
        dest.unlink(missing_ok=True)
        return {**rec, "status": "large", "reason": "size_or_pages", "path": None}
    except Exception as e:
        return {**rec, "status": "error", "reason": f"{type(e).__name__}:{e}"}

# ---- 4. manifest.json(途中終了しても再開できる) ----
def load_manifest():
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"items": {}}

def save_manifest(m):
    counts = {}
    for v in m["items"].values():
        key = v["status"] + (f":{v['reason'].split(':')[0]}" if v["status"] != "downloaded" else "")
        counts[key] = counts.get(key, 0) + 1
    m.update(generated_at=now(), counts=counts,
             settings={"allowed_licenses": sorted(ALLOWED), "large_mb": LARGE_MB,
                       "large_pages": LARGE_PAGES, "hard_mb": HARD_MB,
                       "large_action": LARGE_ACTION})
    tmp = MANIFEST.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, MANIFEST)

def main(path):
    dois = [norm(l) for l in open(path, encoding="utf-8")
            if l.strip() and not l.startswith("#")]
    m = load_manifest()
    for doi in dois:
        old = m["items"].get(doi)
        if old and old["status"] != "error":       # 済みはスキップ。エラーのみ再試行
            continue
        m["items"][doi] = process(doi)
        save_manifest(m)
        print(doi, m["items"][doi]["status"], m["items"][doi].get("reason", ""))
        time.sleep(0.5)

if __name__ == "__main__":
    main(sys.argv[1])        # 例: python fetch_papers.py dois.tx
t
