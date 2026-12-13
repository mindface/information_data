import os

CARDS = [
 # --- 論文・書誌系 ---
 dict(name="OpenAlex", url="https://openalex.org/",
      size="API(従量制の予算あり)。数億件規模", license="データはCC0",
      how_to=('# 1件取得(DOIは無料枠)\n'
              'curl "https://api.openalex.org/works/doi:<DOI>?api_key=$OPENALEX_API_KEY"\n'
              '# キー取得: https://openalex.org/settings/api (無料、2026-02-13から必須)'),
      summary="論文・著者・機関などの書誌と引用関係のインデックス。被引用数、OA状況、関連論文の取得に使う。"
              "予算と単価は変更されるため、公式の認証ページで確認する。"),
 dict(name="Unpaywall_API", url="https://unpaywall.org/products/api",
      size="API。1日10万回までが目安", license="データはCC0表記(要確認)",
      how_to='curl "https://api.unpaywall.org/v2/<DOI>?email=$CONTACT_EMAIL"',
      summary="DOIから、無料で読める版(best_oa_location.url_for_pdf)とライセンスを返す。"
              "取得前の判定(is_oa、license)に使う。"),
 dict(name="Unpaywall_snapshot", url="https://unpaywall.org/products/snapshot",
      size="全件のデータダンプ(サイズは要確認)", license="要確認",
      how_to="サイトの案内に従って取得(10万件を超える照会はAPIではなくこちら)",
      summary="API上限を超える大量照会向けのデータダンプ。"),
 dict(name="Unpaywall_extension", url="https://unpaywall.org/products/extension",
      size="該当なし", license="該当なし",
      how_to="ブラウザに拡張機能を入れる(手動利用。自動取得には使わない)",
      summary="人が論文ページを見るときに、無料版へのリンクを表示するブラウザ拡張。パイプラインの対象外。"),
 dict(name="Crossref_REST", url="https://api.crossref.org/",
      size="API。polite poolでDOI1件は毎秒10件、一覧・検索は毎秒3件", license="書誌メタデータは所有権を主張しない",
      how_to='curl "https://api.crossref.org/works/<DOI>?mailto=$CONTACT_EMAIL"',
      summary="DOIの書誌情報、雑誌名、ライセンスURLを返す。mailto付きでpolite poolを使う。"),
 dict(name="arXiv_API", url="https://info.arxiv.org/help/api/index.html",
      size="API。3秒に1回以内、接続は1本まで", license="論文ごとに異なる(取得前に確認)",
      how_to='curl "https://export.arxiv.org/api/query?search_query=all:crystal&max_results=10"',
      summary="プレプリントの検索と取得。ライセンスは個別論文のページで確認する。"),

 # --- 日本の公的データ ---
 dict(name="CiNii_Research", url="https://cir.nii.ac.jp/",
      size="API(短時間の大量アクセスは遮断あり)", license="要確認(利用規約)",
      how_to=('# appid が必須(CiNiiウェブAPIデベロッパー登録で取得)\n'
              'curl "https://cir.nii.ac.jp/opensearch/articles?q=<語>&format=json&appid=$CINII_APPID"'),
      summary="日本語の論文・学位論文・研究データの書誌検索。本文は掲載先(J-STAGE、機関リポジトリ)にある。"),
 dict(name="NITE_CHRIP", url="https://www.nite.go.jp/",
      size="約26万物質を収載", license="要確認(利用規約と一括提供の有無)",
      how_to="画面の自動巡回はしない。一括データの提供と規約を確認してから取得する",
      summary="化学物質の名称、構造式、CAS番号、法規制・有害性情報。CAS番号でCOD・PDBの物質と結び付ける。"),
 dict(name="JPlatPat", url="https://www.j-platpat.inpit.go.jp/",
      size="特許情報取得APIは日次上限あり(例: 経過情報は400回)", license="要確認(利用規約・費用)",
      how_to=("経過情報: 特許庁の特許情報取得API(登録制)\n"
              "公報などの全文: バルクデータダウンロードサービス(利用申込書による登録)\n"
              "画面のスクレイピングは規約確認まで行わない"),
      summary="日本の特許・意匠・商標の情報。APIは経過情報が中心で、全文検索用ではない。"),
]

for c in CARDS:
    write_dataset_card(c["name"], c["url"], c["size"], c["license"],
                       c["how_to"], c["summary"])

