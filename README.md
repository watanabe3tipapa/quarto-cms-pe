# Quarto CMS PE

Quartoで静的サイトを生成し、Lexicalリッチテキストエディタで記事を編集する個人用CMSです。

## 技術スタック

- **Quarto** - Markdown(.qmd) → HTML サイト生成
- **Flask** - エディタ用APIサーバー (port 8765)
- **Streamlit** - CMSダッシュボード (port 8501)
- **Lexical** - Rich Textエディタ (@lexical/markdown でMarkdown変換)
- **uv** - Python依存管理
- **esbuild** - Lexical JSバンドル

## セットアップ

```bash
# 1. Python依存をインストール
uv sync

# 2. Lexicalフロントエンドをビルド (初回のみ)
cd tools/lexical_frontend && npm install && npm run build && cd ../..
```

## 起動

```bash
bash tools/run_editor.sh
```

| URL | 内容 |
|-----|------|
| http://127.0.0.1:8501 | Streamlitダッシュボード |
| http://127.0.0.1:8765 | Flaskエディタ (contenteditable) |
| http://127.0.0.1:8765/editor/new | Lexicalエディタ (Rich Text) |

## 使い方

### エディタの種類

1. **Flask標準エディタ** (port 8765)
   - contenteditableベースのWYSIWYG
   - フォーマットツールバー付き
   - リアルタイムプレビュー

2. **Lexicalエディタ** (port 8765/editor/new)
   - Meta/Facebook製Rich Textエディタ
   - Markdown ↔ Rich Text 双方向変換
   - Bold/Italic書式、Callout/Diagram挿入

### ワークフロー

1. エディタでコンテンツを作成/編集
2. Save → `content/*.qmd` にMarkdown保存
3. Quarto Render → `_site/` にHTML生成
4. Push → GitHub Pagesに自動デプロイ
5. VM-web-svへ公開（試験用） → Docker Sandboxes上のVM-web-svで配信し、`http://127.0.0.1:48173/` で確認します

投稿一覧の「✏️ PE」リンクから、記事を Quarto Editor PE で開いて編集・コミットできます。

## デプロイ

mainブランチにpush → GitHub Actionsが自動的に:
1. `quarto render`
2. `_site/` → gh-pagesにデプロイ

## 開発

- Lexical JS再ビルド: `cd tools/lexical_frontend && npm run build`
- 詳細は [USAGE.md](USAGE.md) を参照
