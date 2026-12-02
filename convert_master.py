
import csv
import hashlib
import json
import sqlite3
import tempfile
import urllib.request
from pathlib import Path

API = (
    "https://api.github.com/repos/"
    "tts1374/iidx_all_songs_master/releases/latest"
)

VERSIONS = dict(zip(
    ["0", "1", "SS"] + [str(i) for i in range(2, 35)],
    [
        "CS", "1st style", "substream",
        "2nd style", "3rd style", "4th style",
        "5th style", "6th style", "7th style",
        "8th style", "9th style", "10th style",
        "IIDX RED", "HAPPY SKY", "DistorteD",
        "GOLD", "DJ TROOPERS", "EMPRESS",
        "SIRIUS", "Resort Anthem", "Lincle",
        "tricoro", "SPADA", "PENDUAL",
        "copula", "SINOBUZ", "CANNON BALLERS",
        "Rootage", "HEROIC VERSE", "BISTROVER",
        "CastHour", "RESIDENT", "EPOLIS",
        "Pinky Crush", "Sparkle Shower", "ZINRAI"
    ]
))

def fetch(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "iidx-master-auto"}
    )
    with urllib.request.urlopen(req, timeout=90) as res:
        return res.read()

release = json.loads(fetch(API))

assets = {
    a["name"]: a["browser_download_url"]
    for a in release["assets"]
}

meta = json.loads(fetch(assets["latest.json"]))
raw = fetch(assets[meta["file_name"]])

if len(raw) != meta["byte_size"]:
    raise RuntimeError("ファイルサイズ不一致")

if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
    raise RuntimeError("ハッシュ不一致")

with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "master.sqlite"
    db.write_bytes(raw)

    con = sqlite3.connect(db)

    schema = con.execute(
        "SELECT schema_version FROM meta"
    ).fetchone()[0]

    if str(schema) != str(meta["schema_version"]):
        raise RuntimeError("スキーマ不一致")

    aliases = {}

    for tid, scope, alias in con.execute("""
        SELECT textage_id, alias_scope, alias
        FROM music_title_alias
        ORDER BY alias
    """):
        aliases.setdefault(
            (tid, scope), []
        ).append(alias)

    rows = []

    for title, ver, ac, inf, qualifier, tid in con.execute("""
        SELECT title, version, is_ac_active,
               is_inf_active, title_qualifier,
               textage_id
        FROM music
        ORDER BY music_id
    """):
        ver = str(ver)

        rows.append([
            title,
            VERSIONS.get(ver, ver),
            ver,
            ac,
            inf,
            "|".join(aliases.get((tid, "ac"), [])),
            "|".join(aliases.get((tid, "inf"), [])),
            qualifier or "",
            tid
        ])

    con.close()

if len(rows) < 2000:
    raise RuntimeError("取得楽曲数が少なすぎます")

if len({r[8] for r in rows}) != len(rows):
    raise RuntimeError("楽曲IDの重複")

with open(
    "music_master.csv",
    "w",
    encoding="utf-8-sig",
    newline=""
) as f:
    writer = csv.writer(f)
    writer.writerow([
        "曲名", "バージョン", "バージョン番号",
        "AC収録", "INF収録", "AC別名",
        "INF別名", "識別表記", "楽曲ID"
    ])
    writer.writerows(rows)

print(f"変換完了: {len(rows)}曲")
