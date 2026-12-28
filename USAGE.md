# Quarto CMS PE ユーザーマニュアル

Quartoで静的サイトを生成し、ブラウザベースのエディタで記事を編集するCMSツールです。

---

## 概要

このツールでできること：

- **コンテンツ作成**: Rich Textエディタ（Lexical）で記事を書いて、Markdown形式で保存
- **サイト生成**: QuartoでMarkdown(.qmd)ファイルをHTMLサイトに変換
- **公開**: GitHub Pagesに自動デプロイ

---

## 前提条件

| 必要環境 | バージョン |
|---------|-----------|
| Python | 3.10 以上 |
| Node.js | 16 以上 |
| Quarto | 最新版 |
| Git | 最新版 |
| macOS / Linux / WSL | - |

### インストール確認

```bash
# 各ツールのバージョン確認
python3 --version   # → Python 3.10以上
node --version      # → v16以上
quarto --version    # → 最新版
git --version       # → 最新版
```

### 必要ツールのインストール

```bash
# macOSの場合 (Homebrew)
brew install python@3.11 node quarto git

# Node.js (npmはNode.jsに付属)
node --version
```

---

## セットアップ (初回のみ)

### 1. リポジトリをクローン

```bash
git clone https://github.com/<username>/quarto-cms-pe.git
cd quarto-cms-pe
```

### 2. Python依存をインストール

```bash
uv sync
```

> `uv`がない場合: `pip install uv` でインストール

### 3. Lexicalエディタをビルド

```bash
cd tools/lexical_frontend
npm install
npm run build
cd ../..
```

### 4. GitHub Pagesの設定

1. GitHubリポジトリを開く
2. **Settings** → **Pages** → **Source**
3. `gh-pages` ブランチを選択
4. 保存

---

## 起動方法

```bash
bash tools/run_editor.sh
```

自動的に以下が起動します：

| サービス | URL | 用途 |
|---------|-----|------|
| Streamlit | http://127.0.0.1:8501 | ダッシュボード |
| Flask Editor | http://127.0.0.1:8765 | 基本エディタ |
| Lexical Editor | http://127.0.0.1:8765/editor/new | Rich Textエディタ |

> **注意**: ブラウザでhttp://127.0.0.1:8765 か http://127.0.0.1:8501 を開いてください

---

## エディタの使い方

### 方法1: Flask標準エディタ (推奨)

**URL**: http://127.0.0.1:8765

1. **新規作成**: 左メニューの「+ New Post」をクリック
2. **編集**: slug・タイトル・本文を入力
3. **保存**: 「Save」ボタンをクリック
4. **プレビュー**: 右側にリアルタイムプレビューが表示

**書式ツール**:

| ボタン | 機能 |
|--------|------|
| B | 太字 |
| I | 斜体 |
| U | 下線 |
| H1/H2/H3 | 見出し |
| " | 引用 |
| 🔗 | リンク挿入 |
| 🖼 | 画像挿入 |
| • | 箇条書き |
| 1. | 番号付きリスト |
| ▦ | テーブル挿入 |

---

### 方法2: Lexical Rich Textエディタ

**URL**: http://127.0.0.1:8765/editor/new

1. **slug入力**: ファイル名になる英数字 (例: `my-first-post`)
2. **タイトル入力**: 記事タイトル
3. **本文編集**: Rich Textエディタで執筆
4. **保存**: 「Save」ボタンをクリック

**特徴**:
- Microsoft Word風の操作感
- Bold / Italic書式
- Callout / Diagram挿入ボタン
- Markdown形式で自動保存

---

### 方法3: Streamlitダッシュボード

**URL**: http://127.0.0.1:8501

1. 「Open Full Editor」をクリック → Flaskエディタが開く
2. Quick ActionsからRender / Publishを実行

---

## 画像の挿入

### 方法A: アップロード (Flaskエディタ)

1. 左メニューの「画像」セクションを開く
2. 「ファイルを選択」→「📤 Upload」
3. 画像が`/assets/`に保存される
4. エディタで「🖼 画像」ボタン → 画像URLを入力

### 方法B: 外部URL

```
https://example.com/image.jpg
```

---

## サイトビルドと公開

### ローカルプレビュー

#### 方法1: Streamlitダッシュボード

1. 「🔄 Quarto Render」ボタンをクリック
2. 「🚀 Push (Publish)」でgh-pagesにデプロイ

#### 方法2: ターミナル

```bash
cd /path/to/quarto-cms-pe

# HTMLを生成 (_site/ ディレクトリ)
quarto render

# GitHub Pagesに公開
quarto publish gh-pages
```

### 自動デプロイ (おすすめ)

mainブランチにpushすると、GitHub Actionsが自動実行：

```
main push → GitHub Actions → quarto render → gh-pages deploy
```

```bash
git add .
git commit -m "Update content"
git push origin main
```

数分後、 https://<username>.github.io/quarto-cms-pe で公開します。

### VM-web-svへ公開する（試験用）

Flaskエディタの「Publish to VM-web-sv (test)」ボタン、またはStreamlitダッシュボードの「VM-web-svへ公開」ボタンから、ビルド済みサイトを Docker Sandboxes 上のWebサーバー VM-web-sv で配信します。

1. CMSが `quarto render` で `_site/` を生成します。
2. 成果物を `~/vm-web-sv/site/` へコピーし、VM内で `dist/` へビルドします。
3. VM内のWebサーバーを起動し直し、ポートを公開します。

完了すると `http://127.0.0.1:48173/` を開きます。事前に `sbx login` と `sbx policy init balanced` を実行してください。`sbx` が無い場合はエラーを表示します。

### Quarto Editor PEで開く

Flaskエディタの投稿一覧で「✏️ PE」をクリックすると、その記事を Quarto Editor PE（Web版）で開きます。GitHub上の `content/<slug>.qmd` をディープリンクで取り込み、そのまま編集・コミットできます。

---

## 設定変更

### サイトタイトル・ナビゲーション

**URL**: http://127.0.0.1:8765/config

`_quarto.yml` をWeb UIから編集します。

```yaml
website:
  title: "My Blog"
  navbar:
    left:
      - href: index.qmd
        text: Home
      - href: about.qmd
        text: About
```

### テーマ変更

`_quarto.yml`の`format.html.theme`を変更:

```yaml
format:
  html:
    theme: cosmo    # 他に: flatly, litera, minty, pulse, sandstone, simplex, solar, united, lumen, morph, journal, yeti, zephyr
```

---

## AI Assistant (Ollama)

Ollamaをインストール済みの場合、記事作成をAIで支援します。

**URL**: http://127.0.0.1:8765/ollama

### Ollamaのインストール方法

```bash
# macOS
brew install ollama

# 起動
ollama serve

# モデルダウンロード (例: llama3)
ollama pull llama3
```

### 使用方法

1. 「🤖 Ollama」メニューを開く
2. モデルを選択 (llama3, mistral, codellama等)
3. プロンプトを入力 → Send
4. 返答案を「📥 Insert to Editor」でエディタに挿入

---

## ファイル構成

```
quarto-cms-pe/
├── content/           # 記事ファイル (*.qmd)
│   ├── index.qmd
│   └── my-post.qmd
├── assets/            # 画像などの静的ファイル
├── _site/            # 生成されたHTML (自動生成)
├── _quarto.yml       # サイト設定
└── tools/
    └── streamlit_editor.py  # CMSアプリ
```

---

## トラブルシューティング

### Q: エディタが開かない

```bash
# ポート確認
lsof -i :8765
lsof -i :8501

# プロセスをkill
kill -9 <PID>
```

### Q: 「quarto: command not found」

```bash
# macOS
brew install quarto

# または
curl -LO https://quarto.org/download/latest/quarto-mac.pkg
open quarto-mac.pkg
```

### Q: Lexicalエディタが白画面

```bash
# Lexicalを再ビルド
cd tools/lexical_frontend
rm -rf node_modules package-lock.json
npm install
npm run build
```

### Q: GitHub Pagesに公開されない

1. GitHubリポジトリ → Settings → Pages → Sourceが`gh-pages`になっているか確認
2. GitHub Actionsのログを確認 (リポジトリ → Actionsタブ)

### Q: 画像が表示されない

1. 画像が`assets/`フォルダにあるか確認
2. パスが`/assets/filename.jpg`になっているか確認

---

## コマンド早見表

| 操作 | コマンド |
|------|---------|
| 起動 | `bash tools/run_editor.sh` |
| ビルド | `quarto render` |
| 公開 | `quarto publish gh-pages` |
| 停止 | `Ctrl+C` |
| Lexical再ビルド | `cd tools/lexical_frontend && npm run build` |

---

## セキュリティ注意

- このCMSは**ローカル開発用**です
- ネットワークに公開する場合は認証を追加してください
- 機密情報を.envファイルで管理し、コミットしない

---

## サポート

問題が発生した場合は:

1. [DEV-MEMO.md](DEV-MEMO.md) - 開発者向け技術メモ
2. [PLAN_quarto-lexical-pe.md](PLAN_quarto-lexical-pe.md) - 設計・実装計画
3. GitHub Issues - バグ報告・機能リクエスト
