# 録画方法

## 方法1: macOS 標準機能 (推奨)

1. **録画開始**: `Cmd + Shift + 5`
2. **範囲選択** → 「選択した範囲を録音」
3. **録画ボタン** をクリック
4. ブラウザで操作を録画 (下記参照)
5. **録画停止**: `Cmd + Shift + 5` → 「停止ボタン」
6. ~/Movies/ に .mov ファイルとして保存

## 方法2: QuickTime Player

1. QuickTime Player を開く
2. 「ファイル」→「新規画面録画」⌃⌘N
3. 録画ボタンクリック
4. 範囲を選択して録画
5. 保存先を選択

## 録画対象

### Flask標準エディタ
```bash
bash tools/run_editor.sh
# → http://127.0.0.1:8765
```

### Lexicalエディタ
```bash
bash tools/run_editor.sh
# → http://127.0.0.1:8765/editor/new
```

### Streamlitダッシュボード
```bash
bash tools/run_editor.sh
# → http://127.0.0.1:8501
```

## 録画Tips

- 画面録画を始める前に、エディタを先に開いておく
- LexicalエディタのRich Text編集 → Markdown保存のフローがおすすめ
- 画面内に収まるようブラウザウィンドウを適度にリサイズ
