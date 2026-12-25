"""Content 以下のマテリアル一覧を CSV と Markdown チェックリストに出力する。

使い方 (リポジトリルートで):
    python Tools/ListMaterials.py                       # CSV と ShowcaseCandidates.md と docs/MaterialCatalog.md
    python Tools/ListMaterials.py --csv out.csv         # 出力先を変える
    python Tools/ListMaterials.py --domains d.csv       # ドメイン情報を取り込む

- M_ / PP_ / PPI_ / MI_ / MF_ を列挙し、git 履歴の追加日・更新日、
  ジャンル別 Showcase レベルへの採用状況、MI の親、使用 MF を付ける。
- docs/MaterialCatalog.md は README から参照する英語の公開用一覧。
  ShowcaseCandidates.md は作業用チェックリストで、こちらは利用者向けに分類と使い道だけを載せる。
- .uasset / .umap のインポート表を直接読む簡易実装で、UE エディタを起動せずに動く。
  読めない形式のアセットはバイナリから /Game/ パス文字列を拾う。
- ドメイン列は Tools/material_domains.csv (CheckMaterialDomains.py の出力を控えたもの)
  から取る。マテリアルを増やしたらエディタで CheckMaterialDomains.py を流して更新する。
"""
import csv
import os
import re
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

CONTENT = Path("Content")

# 一覧の見出しに使うフォルダの並び。ここに無いものは後ろに五十音順で続く
FOLDER_ORDER = [
    "Materials/Shape", "Materials/SDF", "Materials/Icon",
    "Materials/Leaf/Ginkgo", "Materials/Leaf/MapleLeaf", "Materials/YinYang",
    "Materials/SnowFlake", "Materials/Animation", "Materials/Hex",
    "Materials/Dissolve", "Materials/Dissolve/Other",
    "Materials/Dissolve/Fade/Dot", "Materials/Dissolve/Fade/Hex",
    "Materials/Transition",
    "Materials/PostProcess", "Materials/PostProcess/MaterialFunctions/VHS",
    "Materials/PostProcess/BinocularView", "Materials/PostProcess/ShojiSlide",
    "Materials", "Materials/SciFi", "Materials/Warp", "Materials/Flare",
    "Materials/Caustics", "Materials/Ui",
    "Materials/Ui/LoadingBoxes", "Materials/Ui/LoadingIcon",
    "Materials/Ui/RadarChart", "Materials/Ui/Mitsudomoe", "Materials/Ui/SynthwaveXmas",
    "Export", "Materials/Export", "WIP",
]

# ジャンル別 Showcase レベル。参照を読んで採用状況を判定する。
# 3 つ目はドメインの絞り込みで、None なら参照しているものをすべて数える。
SHOWCASE_LEVELS = [
    ("Shape", CONTENT / "Levels/Showcase_Shape.umap", None),
    ("Seasons", CONTENT / "Levels/Showcase_Seasons.umap", None),
    ("Animation", CONTENT / "Levels/Showcase_Animation.umap", None),
    ("Transition", CONTENT / "Levels/Showcase_Transition.umap", None),
    ("Dissolve", CONTENT / "Levels/Showcase_Dissolve.umap", None),
    ("Hex", CONTENT / "Levels/Showcase_Hex.umap", None),
    # 小道具として図形のマテリアルも置いているので、PostProcess ドメインのものだけ数える
    ("PostProcess", CONTENT / "Levels/Showcase_PostProcess.umap", "PostProcess"),
    # UI はウィジェットに並べて画面に重ねる。マテリアルを参照するのはレベルではなくウィジェット
    ("UI_LoadingIcon", CONTENT / "Widgets/WBP_Showcase_UI_LoadingIcon.uasset", "UI"),
    ("UI_Status", CONTENT / "Widgets/WBP_Showcase_UI_Status.uasset", "UI"),
    ("UI_Graphic", CONTENT / "Widgets/WBP_Showcase_UI_Graphic.uasset", "UI"),
]
LEGACY_LEVEL = CONTENT / "Levels/Showcase.umap"

# 公開用カタログの分類 (見出し, README にも載せる例, フォルダの上 2 階層)。
# PostProcess のものはフォルダに関係なく "Post Process" に入れる (WIP を除く)
CATALOG_CATEGORIES = [
    ("Shapes", "circle, polygon, ring, rounded rectangle, star, heart, grid, yin-yang",
     ["Materials/Shape", "Materials/SDF", "Materials/YinYang"]),
    ("Icons", "star, cherry blossom, gear, hazard mark, radar, loading icons",
     ["Materials/Icon"]),
    ("Seasons", "maple and ginkgo leaves, snowflakes, falling snow",
     ["Materials/Leaf", "Materials/SnowFlake"]),
    ("Animation & Effects", "ECG, waves, tunnels, spirals, hex patterns, sci-fi rings, warp, "
     "lens flare, caustics",
     ["Materials/Animation", "Materials/Hex", "Materials/SciFi", "Materials/Warp",
      "Materials/Flare", "Materials/Caustics", "Materials"]),
    ("Dissolve & Fade", "rectangle, triangle and hex dissolves, dot and hex fades",
     ["Materials/Dissolve"]),
    ("Transitions", "burn, flip, page curl, ripple, warp, zoom blur",
     ["Materials/Transition"]),
    ("Post Process", "VHS, old TV, glitch, night vision, halftone, sumi-e, speed lines, "
     "damage vignette, binocular view, screen transitions",
     ["Materials/PostProcess"]),
    ("UI", "loading icons, gauges, radar chart, 7- and 14-segment displays, potion, outline, "
     "mitsudomoe crest, synthwave Christmas screen",
     ["Materials/Ui", "Export"]),
    ("Work in Progress", "unfinished materials", ["WIP"]),
]
CATALOG_DOMAINS = {"Surface": "Surface", "UI": "UI", "PostProcess": "Post Process"}


PACKAGE_TAG = 0x9E2A83C1
UE5_OPTIONAL_RESOURCES = 1003       # インポートに bImportOptional が付いた版
UE5_ADD_SOFTOBJECTPATH_LIST = 1008
UE5_PACKAGE_SAVED_HASH = 1016
PKG_FILTER_EDITOR_ONLY = 0x80000000


def import_packages(data):
    """パッケージのインポート表から参照先のパッケージパスを読む。読めない形式なら None。

    FName は末尾の _数字 を番号として名前と別に持つ (M_Foo_2 は "M_Foo" と番号 3)。
    そのため文字列を拾うだけでは M_Foo_2 への参照が M_Foo に見える。インポート表なら番号ごと読める。
    PackageFileSummary の並びは UE 5.8 の PackageFileSummary.cpp / ObjectResource.cpp に合わせてある。
    """
    pos = 0

    def i32():
        nonlocal pos
        v = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        return v

    def fstring():
        nonlocal pos
        n = i32()
        if n >= 0:
            s = data[pos:pos + n].decode("latin-1")
            pos += n
        else:
            s = data[pos:pos - 2 * n].decode("utf-16-le")
            pos += -2 * n
        return s.rstrip(chr(0))

    try:
        if struct.unpack_from("<I", data, 0)[0] != PACKAGE_TAG:
            return None
        pos = 4
        legacy = i32()
        if legacy > -8:
            return None                 # UE5 のバージョン番号が無い古い形式
        i32()                           # LegacyUE3Version
        i32()                           # FileVersionUE4
        ue5 = i32()
        i32()                           # FileVersionLicenseeUE4
        if ue5 < UE5_OPTIONAL_RESOURCES:
            return None
        if ue5 >= UE5_PACKAGE_SAVED_HASH:
            pos += 20 + 4               # SavedHash, TotalHeaderSize
        n_custom = i32()                # カスタムバージョン (Guid + int32)
        pos += n_custom * 20            # pos += i32() * 20 だと i32() で進む前の pos に足される
        if ue5 < UE5_PACKAGE_SAVED_HASH:
            i32()                       # TotalHeaderSize
        fstring()                       # PackageName
        flags = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        name_count, name_offset = i32(), i32()
        if ue5 >= UE5_ADD_SOFTOBJECTPATH_LIST:
            pos += 8
        if not flags & PKG_FILTER_EDITOR_ONLY:
            fstring()                   # LocalizationId
        pos += 8 + 8                    # GatherableTextData, Export の数と位置
        import_count, import_offset = i32(), i32()

        pos = name_offset
        names = []
        for _ in range(name_count):
            names.append(fstring())
            pos += 4                    # 名前のハッシュ 2 つ
        out = set()
        for k in range(import_count):
            # ClassPackage, ClassName, OuterIndex, ObjectName, PackageName, bImportOptional = 40 バイト
            _, _, cls, _, outer, obj, num = struct.unpack_from("<7i", data, import_offset + k * 40)
            if outer == 0 and names[cls] == "Package":
                out.add(names[obj] + ("_%d" % (num - 1) if num else ""))
        return out
    except (struct.error, IndexError, UnicodeDecodeError):
        return None


def refs(path):
    """.uasset / .umap が参照する /Game/... のパッケージを返す。

    インポート表を読めればそれを使い、読めない形式ならバイナリから /Game/ の文字列を拾う。
    """
    data = Path(path).read_bytes()
    pkgs = import_packages(data)
    if pkgs is not None:
        return {p for p in pkgs if p.startswith("/Game/")}
    return {m.group().decode() for m in re.finditer(rb"/Game/[A-Za-z0-9_/\-\.]{4,}", data)}


def base_name(ref):
    return ref.split("/")[-1].split(".")[0]


def git_dates():
    """Content 以下の各ファイルの (追加日, 最終更新日) を git 履歴から拾う。

    -M でリネームを検出し、フォルダ移動があっても元の追加日を引き継ぐ。
    """
    log = subprocess.check_output(
        # -M10%: UE はフォルダ移動時に中身も書き換えるので、既定の閾値ではリネームを取り逃す
        ["git", "log", "--name-status", "-M10%", "--format=@@%ad", "--date=short", "--", "Content"],
        text=True, encoding="utf-8", errors="replace")
    added, updated, renamed_from, date = {}, {}, {}, None
    gone, born = defaultdict(list), defaultdict(list)   # 今のコミットで消えた / 増えたパス (ファイル名ごと)

    def pair_moves():
        # 中身の書き換えが大きいと -M10% でも拾えず、移動が D と A に分かれる
        # (2026-11-29 の Bonus -> Dissolve で 2 件)。同じコミットで同じファイル名が
        # 1 つだけ消えて 1 つだけ増えたものは移動とみなす
        for name, new in born.items():
            old = gone.get(name, [])
            if len(new) == 1 and len(old) == 1:
                renamed_from.setdefault(new[0], old[0])
        gone.clear()
        born.clear()

    for line in log.splitlines():
        if line.startswith("@@"):
            pair_moves()
            date = line[2:]
            continue
        parts = line.split("\t")
        if len(parts) < 2 or not re.match(r"^[AMDRC]\d*$", parts[0]):
            continue
        path = parts[-1]
        if parts[0] in ("D", "A"):
            (gone if parts[0] == "D" else born)[path.rsplit("/", 1)[-1]].append(path)
        if parts[0].startswith(("R", "C")) and len(parts) >= 3:
            # 閾値を緩めてあるので、ファイル名が同じ移動だけを履歴の続きとみなす
            if parts[1].rsplit("/", 1)[-1] == path.rsplit("/", 1)[-1]:
                renamed_from.setdefault(path, parts[1])
        updated.setdefault(path, date)   # 最初に出た = 最新
        added[path] = date               # 最後に出た = 最古
    pair_moves()

    def origin(path):
        seen = set()
        while path in renamed_from and path not in seen:
            seen.add(path)
            path = renamed_from[path]
        return path

    return {p: added.get(origin(p), d) for p, d in added.items()}, updated


def dates_for(rel, added, updated):
    """新パスの履歴が無い場合 (移動直後など) は同名の旧パスから日付を引き継ぐ。"""
    key = "Content/" + rel
    if key in added:
        return added[key], updated.get(key, "")
    name = key.rsplit("/", 1)[-1]
    cands = [k for k in added if k.rsplit("/", 1)[-1] == name]
    if len(cands) == 1:
        return added[cands[0]], updated.get(cands[0], "")
    return "", ""


def kind_of(name):
    if name.startswith("MI_") or name.startswith("PPI_"):
        return "MI"
    if name.startswith("MF_"):
        return "MF"
    if name.startswith("PP_") or name.startswith("M_PP"):
        return "PP"
    if name.startswith("M_"):
        return "M"
    return None


def collect(domains_csv=None):
    added, updated = git_dates()
    legacy = {r.split(".")[0] for r in refs(LEGACY_LEVEL)} if LEGACY_LEVEL.exists() else set()
    domains = {}
    if domains_csv and Path(domains_csv).exists():
        for row in csv.DictReader(open(domains_csv, encoding="utf-8")):
            domains[row["name"]] = row["domain"]

    # パッケージパスで照合する。名前で照合すると、別フォルダの同名アセットまで採用扱いになる
    adopted = defaultdict(list)
    for label, path, domain in SHOWCASE_LEVELS:
        if not path.exists():
            continue
        for r in refs(path):
            if domain is None or domains.get(base_name(r)) == domain:
                adopted[r.split(".")[0]].append(label)

    rows = []
    for p in sorted(CONTENT.rglob("*.uasset")):
        name = p.stem
        kind = kind_of(name)
        if kind is None:
            continue
        rel = p.relative_to(CONTENT).as_posix()
        r = refs(p)
        parent = ";".join(sorted({base_name(x) for x in r
                                  if kind == "MI" and ("/M_" in x or "/PP_" in x)}))
        mfs = sorted({base_name(x) for x in r if "/MF_" in x and base_name(x) != name})
        rows.append(dict(
            kind=kind, folder=Path(rel).parent.as_posix(), name=name,
            domain=domains.get(name, ""),
            size_kb=p.stat().st_size // 1024,
            added=dates_for(rel, added, updated)[0], updated=dates_for(rel, added, updated)[1],
            in_legacy_showcase="Y" if "/Game/" + rel[:-7] in legacy else "",
            adopted="+".join(sorted(set(adopted.get("/Game/" + rel[:-7], [])))),
            parent=parent, uses_mf=";".join(mfs)))
    return rows


def write_csv(rows, out):
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def write_markdown(rows, out, has_domains):
    mats = [r for r in rows if r["kind"] in ("M", "PP")]
    kids = defaultdict(list)
    for r in rows:
        if r["kind"] == "MI":
            for parent in r["parent"].split(";"):
                if parent:
                    kids[parent].append(r["name"])
    dup = {n for n, c in Counter(r["name"] for r in mats).items() if c > 1}
    by_folder = defaultdict(list)
    for r in mats:
        by_folder[r["folder"]].append(r)
    order = [f for f in FOLDER_ORDER if f in by_folder]
    order += [f for f in sorted(by_folder) if f not in FOLDER_ORDER]

    counts = Counter(r["adopted"] for r in mats if r["adopted"])
    out_lines = [
        "# Showcase 候補リスト", "",
        "Content 以下の Material / PostProcess マテリアルの全一覧。"
        "ジャンル別 Showcase レベルに載せるものを選ぶための作業用チェックリスト。", "",
        "- 対象: %d 件(M_ %d / PP %d)" % (
            len(mats), sum(1 for r in mats if r["kind"] == "M"),
            sum(1 for r in mats if r["kind"] == "PP")),
        "- `採用` 列はジャンル別 Showcase レベルへの採用状況。空欄はどのレベルにも未掲載",
    ]
    for label, _, _ in SHOWCASE_LEVELS:
        n = sum(1 for r in mats if label in r["adopted"].split("+"))
        out_lines.append("  - %s: %d 件(`Tools/BuildShowcase%s.py`)" % (label, n, label))
    out_lines += [
        "- `旧` 列は初代 Showcase.umap に配置済みのもの",
        "- `MI` 列はそのマテリアルを親にする Material Instance の数。バリエーション展示の目安",
        "- `追加` / `更新` は git 履歴上の日付。`⚠重複` は同名アセットが別フォルダにもあるもの",
    ]
    if has_domains:
        out_lines.append("- `ドメイン` 列はマテリアルドメイン。"
                         "PostProcess のものは `Materials/PostProcess` にまとめてある")
    out_lines += [
        "",
        "このファイルは生成物。編集せず `python Tools/ListMaterials.py` で作り直す"
        "(採用状況は各 Showcase レベルの参照から自動判定される)。",
    ]

    dom_head = " ドメイン |" if has_domains else ""
    dom_sep = ":--:|" if has_domains else ""
    for folder in order:
        out_lines += ["", "## %s" % folder, "",
                      "| 採用 | 名前 | 種別 |%s 旧 | 追加 | 更新 | MI | 備考 |" % dom_head,
                      "|:--:|---|:--:|%s:--:|---|---|:--:|---|" % dom_sep]
        for r in sorted(by_folder[folder], key=lambda r: r["name"]):
            note = []
            if r["name"] in dup:
                note.append("⚠重複")
            if kids.get(r["name"]):
                note.append("MI: " + ", ".join(sorted(kids[r["name"]])))
            dom = (" %s |" % (r["domain"] or "?")) if has_domains else ""
            out_lines.append("| %s | %s | %s |%s %s | %s | %s | %d | %s |" % (
                r["adopted"] or "", r["name"], r["kind"], dom,
                "✓" if r["in_legacy_showcase"] else "",
                r["added"], r["updated"], len(kids.get(r["name"], [])), " / ".join(note)))

    Path(out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return counts


def catalog_category(row):
    top = "/".join(row["folder"].split("/")[:2])
    if top != "WIP" and (row["domain"] == "PostProcess" or row["kind"] == "PP"):
        return "Post Process"
    for label, _, folders in CATALOG_CATEGORIES:
        if top in folders:
            return label
    return "Other"


def anchor(heading):
    """GitHub が見出しに付けるアンカー名。"""
    return re.sub(r"[^a-z0-9 \-]", "", heading.lower()).replace(" ", "-")


def write_catalog(rows, out):
    """README から参照する英語の公開用一覧を書く。"""
    mats = [r for r in rows if r["kind"] in ("M", "PP")]
    mfs = [r for r in rows if r["kind"] == "MF"]
    kids = Counter()
    for r in rows:
        if r["kind"] == "MI":
            for parent in r["parent"].split(";"):
                if parent:
                    kids[parent] += 1
    # MF の利用数はパッケージパスで数える。同名の MF が別フォルダにもあるため
    used = Counter()
    for r in rows:
        if r["kind"] in ("M", "PP", "MF"):
            own = "/Game/%s/%s" % (r["folder"], r["name"])
            paths = {x.split(".")[0] for x in refs(CONTENT / r["folder"] / (r["name"] + ".uasset"))}
            for p in paths:
                if "/MF_" in p and p != own:
                    used[p] += 1

    by_cat = defaultdict(list)
    for r in mats:
        by_cat[catalog_category(r)].append(r)
    cats = [(label, examples) for label, examples, _ in CATALOG_CATEGORIES]
    if by_cat.get("Other"):
        cats.append(("Other", ""))

    dom = Counter(r["domain"] for r in mats)
    lines = [
        "# Material Catalog", "",
        "Every material and material function in this project. "
        "Generated by `python Tools/ListMaterials.py`; do not edit by hand.", "",
        "- Materials: %d (Surface %d / UI %d / Post Process %d)" % (
            len(mats), dom["Surface"], dom["UI"], dom["PostProcess"]),
        "- Material Functions: %d" % len(mfs),
        "- Material Instances: %d" % sum(1 for r in rows if r["kind"] == "MI"),
        "",
        "How to read the tables:", "",
        "- **Domain** tells you where a material goes. Apply **Surface** to a mesh such as a Plane, "
        "set **UI** as the brush of a UMG Image, and add **Post Process** to the Materials array "
        "of a Post Process Volume.",
        "- **Showcase** names the `Content/Levels/Showcase_<name>` level that displays the material.",
        "- **Instances** is the number of Material Instances made from the material.",
        "", "## Summary", "",
        "| Category | Examples | Materials |",
        "|---|---|--:|",
    ]
    for label, examples in cats:
        lines.append("| [%s](#%s) | %s | %d |" % (label, anchor(label), examples,
                                                len(by_cat.get(label, []))))

    for label, _ in cats:
        lines += ["", "## %s" % label, "",
                  "| Name | Folder | Domain | Showcase | Instances |",
                  "|---|---|:--:|:--:|:--:|"]
        for r in sorted(by_cat.get(label, []), key=lambda r: (r["name"].lower(), r["folder"])):
            lines.append("| %s | %s | %s | %s | %s |" % (
                r["name"], r["folder"], CATALOG_DOMAINS.get(r["domain"], r["domain"] or "?"),
                ", ".join(r["adopted"].split("+")) if r["adopted"] else "",
                kids[r["name"]] or ""))

    lines += ["", "## Material Functions", "",
              "**Used by** is the number of materials and functions that call the function.", "",
              "| Name | Folder | Used by |",
              "|---|---|:--:|"]
    for r in sorted(mfs, key=lambda r: (r["folder"], r["name"].lower())):
        lines.append("| %s | %s | %s |" % (
            r["name"], r["folder"], used["/Game/%s/%s" % (r["folder"], r["name"])] or ""))

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv):
    csv_out, md_out, domains = "materials.csv", "ShowcaseCandidates.md", None
    catalog_out = "docs/MaterialCatalog.md"
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--csv" and i + 1 < len(argv):
            csv_out = argv[i + 1]; i += 2
        elif a == "--md" and i + 1 < len(argv):
            md_out = argv[i + 1]; i += 2
        elif a == "--domains" and i + 1 < len(argv):
            domains = argv[i + 1]; i += 2
        elif a == "--catalog" and i + 1 < len(argv):
            catalog_out = argv[i + 1]; i += 2
        elif not a.startswith("--"):
            csv_out = a; i += 1          # 旧来の位置引数
        else:
            i += 1
    if domains is None and Path("Tools/material_domains.csv").exists():
        # CheckMaterialDomains.py の出力を控えたもの。エディタ無しでも列を出せるようにする
        domains = "Tools/material_domains.csv"

    rows = collect(domains)
    write_csv(rows, csv_out)
    write_markdown(rows, md_out, bool(domains))
    write_catalog(rows, catalog_out)
    print("total", len(rows), dict(Counter(r["kind"] for r in rows)))
    print("wrote", csv_out, md_out, "and", catalog_out)
    for label, _, _ in SHOWCASE_LEVELS:
        n = sum(1 for r in rows if r["kind"] in ("M", "PP") and label in r["adopted"].split("+"))
        print("  adopted in %s: %d" % (label, n))


if __name__ == "__main__":
    main(sys.argv[1:])
