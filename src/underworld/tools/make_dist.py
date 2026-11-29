"""配布物を作る: python make_dist.py [--game=uw2]
  UW1: dist/ウルティマアンダーワールド日本語化パッチ/ と dist/UltimaUnderworld_JP.zip
  UW2: dist/ウルティマアンダーワールド2日本語化パッチ/ と dist/UltimaUnderworld2_JP.zip
  - UWJP（UW2JP）.COM・.DAT は試験用の部分を入れずに組み立て直す
  - dosboxULTIMAn_single.conf は GOG の元の設定に、表示の設定（[sdl] output=opengl、[render] glshader=sharp）と
    autoexec の LH ????.COM を足したもの
  - DOSBOX\\opengl32.dll は glu/out64 の 64 ビット版（GOG 付属の dosbox-staging 用）
  - DOSBOX_32bit\\opengl32.dll は glu/out32 の 32 ビット版（DOSBox 0.74 などの 32 ビットの DOSBox 用）
  - UW2 は glu/out64_uw2・glu/out32_uw2 を使う（中身は同じで、バージョン情報だけが違う）"""
import os, re, sys, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.normpath(os.path.join(HERE, '..'))
GAMES = {
    'uw1': dict(dir=os.path.normpath(os.path.join(WORK, '..')), conf='dosboxULTIMA1_single.conf', name='UWJP',
                folder='ウルティマアンダーワールド日本語化パッチ', zip='UltimaUnderworld_JP.zip',
                tsv='uw1_ur_ja.tsv', readme='はじめにお読みください.txt'),
    'uw2': dict(dir=os.path.normpath(os.path.join(WORK, '..', '..', 'Ultima Underworld 2')), conf='dosboxULTIMA2_single.conf',
                name='UW2JP', folder='ウルティマアンダーワールド2日本語化パッチ', zip='UltimaUnderworld2_JP.zip',
                tsv='uw2_ur_ja.tsv', readme='uw2_はじめにお読みください.txt'),
}


def patched_conf(g):
    """GOG 版と Steam 版のどちらでも使える起動設定。
    ゲームのフォルダに game.gog があれば GOG 版の手順（cloud_saves を重ね、game.gog を D: にして GOG.BAT）、
    なければ Steam 版の手順（game.bin を D: にして、設定の中のランチャー）。どちらも先に ????.COM を読み込む。
    元の設定: GOG 版はゲームのフォルダ（パッチ入りなら backup_<game>_real）、Steam 版は orig_steam/<game>"""
    t = open(os.path.join(g['dir'], g['conf']), 'rb').read().decode('latin1')
    if t.startswith('# Japanese patch'):  # ゲームのフォルダにはもうパッチが入っている。元の設定は backup_<game>_real に取ってある
        t = open(os.path.join(WORK, 'backup_' + g['key'] + '_real', g['conf']), 'rb').read().decode('latin1')
    s = open(os.path.join(WORK, 'orig_steam', g['key'], g['conf']), 'rb').read().decode('latin1')
    gl = t.replace('\r\n', '\n').split('\n'); sl = s.replace('\r\n', '\n').split('\n')
    mount = lambda ls: next(i for i, l in enumerate(ls) if re.fullmatch(r'(?i)mount c "\.\."\s*', l))
    gi, si = mount(gl), mount(sl)
    com = 'LH ' + g['name'] + '.COM'
    # GOG 版: mount C ".." の後ろ（cloud_saves・game.gog・c:・GOG.BAT）。GOG.BAT の前に常駐部
    gog = [l for l in gl[gi + 1:] if l.strip()]
    assert gog[-1].upper() == 'GOG.BAT' and gog[-2].lower() == 'c:' and 'game.gog' in gog[-3], 'GOG の起動設定の形が違う'
    gog[-1:-1] = [com]
    # Steam 版: mount C ".." の後ろ。game.bin を D: にした直後に C: で常駐部を読み込み、元のランチャーへ続ける
    steam = [l for l in sl[si + 1:] if not l.startswith('#mount')]
    k = next(i for i, l in enumerate(steam) if 'game.bin' in l and l.lower().startswith('imgmount'))
    steam[k + 1:k + 1] = ['c:', com]
    assert steam[k + 3].lower() == 'd:' and any(l.lower() == 'exit' for l in steam), 'Steam の起動設定の形が違う'
    while steam and not steam[-1].strip(): steam.pop()
    head = ['# Japanese patch: OpenGL output (for DOSBOX\\opengl32.dll) and sharp scaling',
            '# Works with both the GOG version (game.gog) and the Steam version (game.bin)',
            '[sdl]', 'output=opengl', '', '[render]', 'glshader=sharp', '']
    body = gl[:gi + 1] + ['if exist C:\\GAME.GOG goto gogver'] + steam + ['', ':gogver'] + gog + ['']
    return '\r\n'.join(head + body).encode('latin1')


def main(game):
    g = dict(GAMES[game], key=game)
    out = os.path.join(WORK, 'dist', g['folder']); zpath = os.path.join(WORK, 'dist', g['zip'])
    env = dict(os.environ); env.pop('UWJP_TEST', None)
    build = os.path.join(WORK, 'build', 'release_' + game)
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build_uwjp.py'),
                        os.path.join(WORK, 'translation', g['tsv']), build, '--game=' + game], env=env,
                       capture_output=True, text=True, encoding='utf-8')
    print(r.stdout[-400:], r.stderr[-400:])
    if r.returncode: sys.exit('組み立てに失敗')
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(os.path.join(out, 'DOSBOX')); os.makedirs(os.path.join(out, 'DOSBOX_32bit'))
    for f in (g['name'] + '.COM', g['name'] + '.DAT'): shutil.copy(os.path.join(build, f), os.path.join(out, f))
    open(os.path.join(out, g['conf']), 'wb').write(patched_conf(g))
    for b, d in ((64, 'DOSBOX'), (32, 'DOSBOX_32bit')):
        shutil.copy(os.path.join(WORK, 'glu', 'out%d%s' % (b, '_uw2' if game == 'uw2' else ''), 'opengl32.dll'),
                    os.path.join(out, d, 'opengl32.dll'))
    ini = ['; 日本語化パッチの表示の設定（DOSBOX フォルダの opengl32.dll が読みます）', '[view]',
           '; 日本語の字の形: shinonome（東雲フォント 12 ドット）または misaki（美咲フォント 8 ドット）', 'font=shinonome',
           '; うまく表示されないとき 1 にすると、ultima_ja.log に記録します', 'log=0', '']
    for d in ('DOSBOX', 'DOSBOX_32bit'):
        open(os.path.join(out, d, 'ultima_ja.ini'), 'wb').write('\r\n'.join(ini).encode('cp932'))
    readme = open(os.path.join(WORK, 'dist_src', g['readme']), encoding='utf-8').read()
    open(os.path.join(out, 'はじめにお読みください.txt'), 'wb').write(
        b'\xef\xbb\xbf' + readme.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8'))
    if os.path.exists(zpath): os.remove(zpath)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for dp, _, fns in os.walk(out):
            for fn in fns:
                p = os.path.join(dp, fn)
                z.write(p, os.path.relpath(p, os.path.dirname(out)))
    for dp, _, fns in os.walk(out):
        for fn in fns:
            p = os.path.join(dp, fn); print('%-60s %8d' % (os.path.relpath(p, out), os.path.getsize(p)))
    print(zpath, os.path.getsize(zpath))


if __name__ == '__main__':
    main(next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--game=')), 'uw1'))
