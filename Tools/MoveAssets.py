"""アセットをフォルダごと、または 1 つずつ移動し、参照を張り替える (UE エディタ用)。

移動表 (テキストファイル) を環境変数 MOVE_PLAN で渡す。1 行に 1 件、`移動元 -> 移動先フォルダ`:

    # フォルダを書くと直下のアセットだけを動かす (サブフォルダは別の行に書く)
    /Game/Materials/OldFolder -> /Game/Materials/NewFolder
    # アセットを書くとそれだけを動かす
    /Game/Materials/OldFolder/Sub/M_Example -> /Game/Materials/NewFolder

既定はドライランで、何が動くか、保存し直す参照元、問題点だけを出す。
実際に動かすときは MOVE_APPLY=1、終わったらエディタを閉じるなら MOVE_QUIT=1 を付ける。

  UnrealEditor-Cmd.exe <uproject> -EnablePlugins=PythonScriptPlugin
      -ExecCmds="py <repo>/Tools/MoveAssets.py" -unattended -nosplash

MovePostProcessMaterials.py (2026-09-19) は 1 件ずつ動かしたため、親より先に動いた MI が
親の旧パスを指したまま残った。ここでは次の順で行う。
  1. 全件を AssetTools.rename_assets で一度に動かす
  2. 動かしたアセットと、移動前にそれを参照していたパッケージをすべて保存し直す
  3. 旧パスに残ったリダイレクタを、参照元が無いことを確かめてから消す
     (delete_asset だけではファイルが残ることがあるので、残ったファイルも消す)
  4. 空になった移動元フォルダを消す
  5. 保存し直したパッケージの依存に旧パスが残っていないかを確かめる
移動先に同名のアセットがある、移動元にリダイレクタがあるなど問題が 1 つでもあれば、何も動かさない。
"""
import os

import unreal

APPLY = os.environ.get("MOVE_APPLY") == "1"
PLAN = os.environ.get("MOVE_PLAN", "")

eal = unreal.EditorAssetLibrary
ar = unreal.AssetRegistryHelpers.get_asset_registry()
tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("[Move] " + str(msg))


def dep_options():
    return unreal.AssetRegistryDependencyOptions(
        include_soft_package_references=True, include_hard_package_references=True)


def read_plan(path):
    rules = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            if "->" not in line:
                raise ValueError("%s:%d: '移動元 -> 移動先' の形ではない: %s" % (path, n, line))
            src, dst = (s.strip().rstrip("/") for s in line.split("->", 1))
            rules.append((src, dst))
    return rules


def class_of(data):
    return str(data.asset_class_path.asset_name)


def expand(rules):
    """(移動元パッケージ, 移動先フォルダ, 名前) の一覧と問題点の一覧を返す。"""
    moves, problems = [], []
    for src, dst in rules:
        if eal.does_asset_exist(src):
            items = [eal.find_asset_data(src)]
        elif eal.does_directory_exist(src):
            items = list(ar.get_assets_by_path(src, recursive=False))
            if not items:
                problems.append("%s: 直下にアセットが無い" % src)
        else:
            problems.append("%s: 見つからない" % src)
            continue
        for data in items:
            pkg = str(data.package_name)
            if class_of(data) == "ObjectRedirector":
                problems.append("%s: リダイレクタ (先に片付ける)" % pkg)
                continue
            moves.append((pkg, dst, str(data.asset_name)))

    seen = {}
    for src, dst, name in moves:
        dest = dst + "/" + name
        if eal.does_asset_exist(dest):
            problems.append("%s: 移動先に同名あり %s" % (src, dest))
        if dest.lower() in seen:
            problems.append("%s: %s と同じ移動先 %s" % (src, seen[dest.lower()], dest))
        seen[dest.lower()] = src
    return sorted(moves), problems


def game_referencers(pkg):
    return {str(r) for r in (ar.get_referencers(pkg, dep_options()) or [])
            if str(r).startswith("/Game/")}


def empty_folders(rules):
    """移動元フォルダとその親のうち、アセットが残っていないもの (深い順)。"""
    cands = set()
    for src, _ in rules:
        folder = src if eal.does_directory_exist(src) and not eal.does_asset_exist(src) \
            else src.rsplit("/", 1)[0]
        while folder.count("/") > 1:          # /Game そのものは見ない
            cands.add(folder)
            folder = folder.rsplit("/", 1)[0]
    return [f for f in sorted(cands, key=lambda f: -f.count("/"))
            if eal.does_directory_exist(f) and not eal.does_directory_have_assets(f, recursive=True)]


def apply(rules, moves, referencers):
    new_of = {src: dst + "/" + name for src, dst, name in moves}

    # 1. まとめて動かす
    data = [unreal.AssetRenameData(asset=unreal.load_asset(src), new_package_path=dst, new_name=name)
            for src, dst, name in moves]
    if not tools.rename_assets(data):
        log("rename_assets が失敗を返した。続きの結果を確かめること")

    # 2. 動かしたものと参照元を保存し直す (参照元が動いた場合は新しいパスで)
    to_save = sorted({new_of.get(r, r) for r in referencers} | set(new_of.values()))
    for pkg in to_save:
        if not eal.does_asset_exist(pkg):
            log("   MISSING after move: %s" % pkg)
            continue
        unreal.load_asset(pkg)
        log("   saved %s: %s" % (pkg, eal.save_asset(pkg, only_if_is_dirty=False)))

    # 3. 旧パスのリダイレクタを消す
    ar.scan_paths_synchronous(["/Game"], force_rescan=True)
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    for src in sorted(new_of):
        data = eal.find_asset_data(src)
        if data.is_valid():
            if class_of(data) != "ObjectRedirector":
                log("   旧パスにリダイレクタ以外が残っている: %s (%s)" % (src, class_of(data)))
                continue
            refs = game_referencers(src) - {src}
            if refs:
                log("   KEEP redirector %s, referencers: %s" % (src, sorted(refs)))
                continue
            eal.delete_asset(src)
        path = os.path.join(content_dir, src[len("/Game/"):] + ".uasset")
        if os.path.exists(path):
            try:
                os.remove(path)
                log("   removed leftover file %s" % path)
            except OSError as e:
                log("   FAILED to remove %s: %s" % (path, e))

    # 4. 空になったフォルダを消す
    for folder in empty_folders(rules):
        log("   delete empty folder %s: %s" % (folder, eal.delete_directory(folder)))

    # 5. 旧パスへの依存が残っていないか
    ar.scan_paths_synchronous(["/Game"], force_rescan=True)
    stale = []
    for pkg in to_save:
        for dep in ar.get_dependencies(pkg, dep_options()) or []:
            if str(dep) in new_of:
                stale.append((pkg, str(dep)))
    for pkg, dep in stale:
        log("   STALE %s still depends on %s" % (pkg, dep))
    log("moved %d, re-saved %d, stale references %d" % (len(moves), len(to_save), len(stale)))


def main():
    if not PLAN:
        log("MOVE_PLAN に移動表のパスを指定する")
        return
    rules = read_plan(PLAN)
    moves, problems = expand(rules)
    moved = {src for src, _, _ in moves}
    referencers = set()
    for src, _, _ in moves:
        referencers |= game_referencers(src)
    outside = sorted(referencers - moved)

    log("%s: %d 件を移動, 外部の参照元 %d 件, 問題 %d 件"
        % ("実行" if APPLY else "ドライラン", len(moves), len(outside), len(problems)))
    for src, dst, name in moves:
        log("   %s  ->  %s/%s" % (src, dst, name))
    for r in outside:
        log("   referencer %s" % r)
    for p in problems:
        log("   PROBLEM " + p)

    if APPLY:
        if problems:
            log("問題があるので何も動かさない")
        else:
            apply(rules, moves, referencers)


try:
    main()
finally:
    # 例外で止まってもエディタを閉じる (閉じないとコマンドラインの実行が終わらない)
    if os.environ.get("MOVE_QUIT") == "1":
        unreal.SystemLibrary.quit_editor()
