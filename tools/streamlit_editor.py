import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
import frontmatter
import subprocess
import threading
from flask import Flask, request, jsonify, send_from_directory, redirect
import datetime
import shutil
import webbrowser
from urllib.parse import quote

BASE_DIR = Path(__file__).resolve().parents[1]
CONTENT_DIR = BASE_DIR / "content"
STATIC_DIR = BASE_DIR / "app" / "static"
CONTENT_DIR.mkdir(exist_ok=True)

flask_app = Flask("editor_server", static_folder=str(STATIC_DIR))

VM_WEB_SV_DIR = Path.home() / "vm-web-sv"
VM_WEB_SV_URL = "http://127.0.0.1:48173/"
VM_WEB_SV_BUILD_PY = (
    "import shutil\n"
    "from pathlib import Path\n\n"
    "root = Path(__file__).resolve().parent\n"
    "site = root / 'site'\n"
    "dist = root / 'dist'\n"
    "if dist.exists():\n"
    "    shutil.rmtree(dist)\n"
    "shutil.copytree(site, dist)\n"
    "print('built vm-web-sv dist')\n"
)
VM_WEB_SV_RESTART_SCRIPT = (
    "if [ -f /tmp/vm-web-sv.pid ]; then kill $(cat /tmp/vm-web-sv.pid) 2>/dev/null || true; sleep 1; fi; "
    "nohup python3 -m http.server 8000 --directory dist >/tmp/vm-web-sv-server.log 2>&1 & "
    "echo $! > /tmp/vm-web-sv.pid; sleep 1; curl -fs http://127.0.0.1:8000/ >/dev/null"
)


def editor_pe_url(post: str) -> str:
    file_param = quote(f"content/{post}.qmd", safe="/")
    return (
        "https://quarto-editor-pe.vercel.app/editor"
        f"?repo=watanabe3tipapa/quarto-cms-pe&file={file_param}&ref=main"
    )


def _run_cmd(cmd, cwd=None):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()[:800]
        raise RuntimeError(detail or f"command failed: {cmd[:3]}")
    return result


def publish_to_vm_web_sv() -> str:
    _run_cmd(["quarto", "render"], cwd=str(BASE_DIR))
    site_src = BASE_DIR / "_site"
    if not site_src.exists():
        raise RuntimeError("quarto render の出力 (_site/) が見つかりません")
    VM_WEB_SV_DIR.mkdir(parents=True, exist_ok=True)
    dest_site = VM_WEB_SV_DIR / "site"
    if dest_site.exists():
        shutil.rmtree(dest_site)
    shutil.copytree(site_src, dest_site)
    (VM_WEB_SV_DIR / "build.py").write_text(VM_WEB_SV_BUILD_PY, encoding="utf-8")
    ws = str(VM_WEB_SV_DIR)
    ls = _run_cmd(["sbx", "ls"])
    if "VM-web-sv" not in ls.stdout:
        _run_cmd(["sbx", "--no-input", "create", "--name", "VM-web-sv", "opencode", ws])
    check = subprocess.run(
        ["sbx", "exec", "--no-progress", "VM-web-sv", "python3", "--version"],
        capture_output=True, text=True,
    )
    if check.returncode != 0:
        _run_cmd(["sbx", "exec", "--no-progress", "VM-web-sv", "sh", "-lc",
                  "sudo -n apt-get update -qq && sudo -n apt-get install -y -qq python3"])
    _run_cmd(["sbx", "exec", "--no-progress", "-w", ws, "VM-web-sv", "python3", "build.py"])
    _run_cmd(["sbx", "exec", "--no-progress", "-w", ws, "VM-web-sv", "sh", "-lc", VM_WEB_SV_RESTART_SCRIPT])
    _run_cmd(["sbx", "port", "publish", "VM-web-sv", "48173:8000"])
    return VM_WEB_SV_URL


@flask_app.route("/publish-vm", methods=["POST"])
def publish_vm():
    try:
        url = publish_to_vm_web_sv()
        return jsonify(ok=True, url=url)
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 500


@flask_app.route("/")
def index():
    posts = sorted([p.stem for p in CONTENT_DIR.glob("*.qmd")])
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Quarto Editor</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body { padding: 20px; background: #f5f5f5; }
            .sidebar { background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
            .post-list { list-style: none; padding: 0; }
            .post-list li { padding: 8px; border-bottom: 1px solid #eee; }
            .post-list li a { text-decoration: none; color: #333; }
            .post-list li a:hover { color: #0d6efd; }
            .btn-action { margin: 5px; }
            .status-lamp { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }
            .status-idle { background: #ccc; }
            .status-success { background: #28a745; }
            .status-error { background: #dc3545; }
            .status-running { background: #ffc107; animation: pulse 1s infinite; }
            @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
        </style>
    </head>
    <body>
        <div class="container-fluid">
            <div class="row">
                <div class="col-md-3">
                    <div class="sidebar">
                        <h4>Quarto Editor</h4>
                        <hr>
                        <h5>Posts</h5>
                        <ul class="post-list">
                            <li><a href="/editor/new">+ New Post</a></li>
    """
    for post in posts:
        html += (
            f'<li><a href="/editor/{post}">{post}</a> '
            f'<a href="{editor_pe_url(post)}" target="_blank" rel="noopener" '
            f'title="Quarto Editor PEで開く">✏️ PE</a></li>'
        )

    html += """
                        </ul>
                        <hr>
                        <h5>Images</h5>
                        <form action="/upload" method="post" enctype="multipart/form-data" target="upload-frame">
                            <input type="file" name="file" accept="image/*" class="form-control form-control-sm" style="margin-bottom:5px;">
                            <button type="submit" class="btn btn-secondary btn-sm">📤 Upload</button>
                        </form>
                        <iframe name="upload-frame" style="display:none;"></iframe>
                        <div id="upload-list" style="max-height:100px;overflow-y:auto;font-size:11px;">
    """

    # List existing images in assets
    if (BASE_DIR / "assets").exists():
        for img in sorted((BASE_DIR / "assets").glob("*")):
            if img.suffix.lower() in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
                html += f'<div>{img.name} <a href="/assets/{img.name}" target="_blank">🔗</a></div>'

    html += """
                        </div>
                        <hr>
                        <h5>Settings</h5>
                        <a href="/config" class="btn btn-warning btn-sm btn-action" style="margin-bottom:5px;">⚙️ _quarto.yml</a>
                        <hr>
                        <h5>AI Assistant</h5>
                        <a href="/ollama" class="btn btn-info btn-sm btn-action" style="margin-bottom:5px;">🤖 Ollama</a>
                        <hr>
                        <h5>Actions</h5>
                        <div id="status-render">
                            <span class="status-lamp status-idle" id="lamp-render"></span>
                            <a href="/quarto/render" class="btn btn-primary btn-sm btn-action" onclick="setRunning('render')">Quarto Render</a>
                        </div>
                        <hr>
                        <h5>Publish Target</h5>
                        <select id="publish-target" class="form-select form-select-sm" style="margin-bottom:5px;">
                            <option value="gh-pages">gh-pages (GitHub Pages)</option>
                            <option value="main">main branch</option>
                            <option value="custom">Custom...</option>
                        </select>
                        <div id="custom-target" style="display:none;margin-bottom:5px;">
                            <input type="text" id="custom-branch" class="form-control form-control-sm" placeholder="branch name">
                        </div>
                        <div id="status-publish">
                            <span class="status-lamp status-idle" id="lamp-publish"></span>
                            <button onclick="publish()" class="btn btn-success btn-sm btn-action">Push (Publish)</button>
                        </div>
                        <div id="status-vm">
                            <span class="status-lamp status-idle" id="lamp-vm"></span>
                            <button onclick="publishVm()" class="btn btn-info btn-sm btn-action">Publish to VM-web-sv (test)</button>
                        </div>
                        <hr>
                        <div id="status-msg" style="font-size:12px;color:#666;"></div>
                    </div>
                </div>
                <div class="col-md-9">
                    <iframe src="/editor/new" style="width:100%;height:80vh;border:none;" id="editor-frame"></iframe>
                </div>
            </div>
        </div>
        <script>
            document.getElementById('publish-target').addEventListener('change', function() {
                document.getElementById('custom-target').style.display = 
                    this.value === 'custom' ? 'block' : 'none';
            });
            
            function setRunning(type) {
                document.getElementById('lamp-' + type).className = 'status-lamp status-running';
                document.getElementById('status-msg').textContent = type === 'render' ? 'Rendering...' : 'Publishing...';
            }
            
            function setSuccess(type, msg) {
                document.getElementById('lamp-' + type).className = 'status-lamp status-success';
                document.getElementById('status-msg').textContent = msg || 'Done!';
                setTimeout(() => {
                    document.getElementById('lamp-' + type).className = 'status-lamp status-idle';
                }, 3000);
            }
            
            function setError(type, msg) {
                document.getElementById('lamp-' + type).className = 'status-lamp status-error';
                document.getElementById('status-msg').textContent = 'Error: ' + msg;
            }
            
            function publish() {
                const target = document.getElementById('publish-target').value;
                const branch = target === 'custom' ? document.getElementById('custom-branch').value : target;
                
                if (!branch) { alert('Please select or enter a target branch'); return; }
                
                setRunning('publish');
                fetch('/quarto/publish?target=' + encodeURIComponent(branch), {method: 'POST'})
                    .then(r => r.text())
                    .then(html => {
                        if (html.includes('Published') || html.includes('Done')) {
                            setSuccess('publish', 'Published to ' + branch);
                        } else {
                            setError('publish', html);
                        }
                    })
                    .catch(e => setError('publish', e.message));
            }

            function publishVm() {
                setRunning('vm');
                fetch('/publish-vm', {method: 'POST'})
                    .then(r => r.json().then(d => ({ok: r.ok, d: d})))
                    .then(({ok, d}) => {
                        if (ok && d.url) {
                            setSuccess('vm', 'Published: ' + d.url);
                            window.open(d.url, '_blank');
                        } else {
                            setError('vm', (d && d.error) || 'Publish failed');
                        }
                    })
                    .catch(e => setError('vm', e.message));
            }
        </script>
    </body>
    </html>
    """
    return html


@flask_app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return "<script>alert('No file selected');</script>"

    file = request.files["file"]
    if file.filename == "":
        return "<script>alert('No file selected');</script>"

    if file:
        import uuid

        ext = (
            file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "jpg"
        )
        filename = f"{uuid.uuid4().hex[:8]}.{ext}"
        assets_dir = BASE_DIR / "assets"
        assets_dir.mkdir(exist_ok=True)
        filepath = assets_dir / filename
        file.save(str(filepath))
        return f"<script>alert('Uploaded: {filename}'); window.location='/';</script>"

    return "<script>alert('Upload failed');</script>"


@flask_app.route("/assets/<path:filename>")
def serve_assets(filename):
    assets_dir = BASE_DIR / "assets"
    if not assets_dir.exists():
        return "Assets not found", 404
    return send_from_directory(assets_dir, filename)


@flask_app.route("/config")
def config_editor():
    config_file = BASE_DIR / "_quarto.yml"

    if request.method == "POST":
        content = request.form.get("content", "")
        config_file.write_text(content, encoding="utf-8")
        return f"<script>alert('Saved!'); window.location='/config';</script>"

    initial_content = (
        config_file.read_text(encoding="utf-8") if config_file.exists() else ""
    )

    lines = initial_content.split("\n")
    line_count = len(lines)

    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>_quarto.yml Editor (nano style)</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body {{ padding: 20px; background: #f5f5f5; }}
        .editor-container {{ background: white; padding: 20px; border-radius: 8px; }}
        .editor-wrapper {{
            display: flex;
            border: 1px solid #ddd;
            font-family: monospace;
            font-size: 14px;
            line-height: 1.5;
        }}
        .line-numbers {{
            background: #f0f0f0;
            padding: 10px 8px;
            text-align: right;
            color: #666;
            border-right: 1px solid #ddd;
            user-select: none;
            min-width: 40px;
        }}
        textarea {{
            flex: 1;
            border: none;
            padding: 10px;
            font-family: monospace;
            font-size: 14px;
            line-height: 1.5;
            resize: none;
            outline: none;
        }}
        .status-lamp {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }}
        .status-idle {{ background: #ccc; }}
        .status-success {{ background: #28a745; }}
        .status-error {{ background: #dc3545; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="editor-container">
            <h3>⚙️ _quarto.yml Editor (nano style)</h3>
            <p><a href="/">← Back to Home</a> | <kbd>Ctrl+O</kbd> Save | <kbd>Ctrl+Y</kbd> Line up | <kbd>Ctrl+V</kbd> Line down</p>
            <form method="POST" id="editor-form">
                <div class="mb-3">
                    <span class="status-lamp status-idle" id="lamp-save"></span>
                    <button type="submit" class="btn btn-success">Save (Ctrl+O)</button>
                    <span id="status-msg" style="margin-left:10px;"></span>
                </div>
                <div class="editor-wrapper">
                    <div class="line-numbers" id="line-numbers">
                        {"".join(f"{i + 1}<br>" for i in range(line_count))}
                    </div>
                    <textarea name="content" id="content" rows="{line_count}" style="min-height: 500px;">{initial_content.replace("<", "&lt;").replace(">", "&gt;")}</textarea>
                </div>
            </form>
        </div>
    </div>
    <script>
        const textarea = document.getElementById('content');
        const lineNumbers = document.getElementById('line-numbers');
        
        function updateLineNumbers() {{
            const lines = textarea.value.split('\\n').length;
            lineNumbers.innerHTML = Array.from({{length: lines}}, (_, i) => i + 1).join('<br>');
        }}
        
        textarea.addEventListener('input', updateLineNumbers);
        textarea.addEventListener('scroll', () => {{
            lineNumbers.scrollTop = textarea.scrollTop;
        }});
        
        textarea.addEventListener('keydown', (e) => {{
            if (e.ctrlKey && e.key === 'o') {{
                e.preventDefault();
                document.getElementById('editor-form').submit();
            }}
        }});
    </script>
</body>
</html>
    """
    return html


@flask_app.route("/ollama")
def ollama_chat():
    html = """
<!DOCTYPE html>
<html>
<head>
    <title>Ollama AI Assistant</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { padding: 20px; background: #f5f5f5; }
        .chat-container { max-width: 800px; margin: 0 auto; }
        .message { padding: 10px 15px; margin: 5px 0; border-radius: 10px; }
        .user-msg { background: #dcf8c6; margin-left: 20%; }
        .ai-msg { background: white; margin-right: 20%; }
        .model-select { margin-bottom: 10px; }
        .status-lamp { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }
        .status-idle { background: #ccc; }
        .status-running { background: #ffc107; }
        .status-success { background: #28a745; }
        .status-error { background: #dc3545; }
    </style>
</head>
<body>
    <div class="container chat-container">
        <h3>🤖 Ollama AI Assistant</h3>
        <p><a href="/">← Back to Home</a></p>
        
        <div class="model-select">
            <select id="model" class="form-select" style="width:auto;display:inline-block;">
                <option value="llama3">llama3</option>
                <option value="mistral">mistral</option>
                <option value="codellama">codellama</option>
                <option value="phi3">phi3</option>
            </select>
            <button onclick="checkModels()" class="btn btn-sm btn-secondary">🔄 Refresh</button>
            <span class="status-lamp status-idle" id="lamp-status"></span>
            <span id="status-text" style="font-size:12px;"></span>
        </div>
        
        <div id="chat-history" style="height: 400px; overflow-y: auto; border: 1px solid #ddd; padding: 10px; background: white; margin-bottom: 10px;">
            <div class="message ai-msg">Hello! I'm your AI assistant. Select a model and start chatting!</div>
        </div>
        
        <div class="input-group">
            <input type="text" id="prompt" class="form-control" placeholder="Enter your message..." onkeypress="if(event.key==='Enter')sendMessage()">
            <button onclick="sendMessage()" class="btn btn-primary">Send</button>
            <button onclick="clearChat()" class="btn btn-outline-secondary">Clear</button>
        </div>
    </div>
    
    <script>
        const modelSelect = document.getElementById('model');
        
        async function checkModels() {
            document.getElementById('lamp-status').className = 'status-lamp status-running';
            document.getElementById('status-text').textContent = 'Checking...';
            try {
                const res = await fetch('http://localhost:11434/api/tags');
                if (res.ok) {
                    const data = await res.json();
                    const models = data.models || [];
                    modelSelect.innerHTML = models.map(m => 
                        '<option value="' + m.name + '">' + m.name + '</option>'
                    ).join('');
                    document.getElementById('lamp-status').className = 'status-lamp status-success';
                    document.getElementById('status-text').textContent = models.length + ' models';
                } else {
                    throw new Error('Ollama not running');
                }
            } catch(e) {
                document.getElementById('lamp-status').className = 'status-lamp status-error';
                document.getElementById('status-text').textContent = 'Error: ' + e.message;
            }
        }
        
        async function sendMessage() {
            const prompt = document.getElementById('prompt').value.trim();
            if (!prompt) return;
            
            const model = modelSelect.value;
            const chat = document.getElementById('chat-history');
            
            chat.innerHTML += '<div class="message user-msg">' + prompt + '</div>';
            chat.innerHTML += '<div class="message ai-msg" id="loading">Thinking...</div>';
            document.getElementById('prompt').value = '';
            chat.scrollTop = chat.scrollHeight;
            
            try {
                const res = await fetch('http://localhost:11434/api/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        model: model,
                        prompt: prompt,
                        stream: false
                    })
                });
                
                const data = await res.json();
                const response = data.response || 'No response';
                
                const msgId = 'msg-' + Date.now();
                document.getElementById('loading').id = msgId;
                const msgDiv = document.getElementById(msgId);
                msgDiv.innerHTML = response + '<br><br>' +
                    '<button onclick="showPreview(\\'' + msgId + '\\')" class="btn btn-sm btn-secondary">👁 Preview</button> ' +
                    '<button onclick="insertToEditor(\\'' + msgId + '\\')" class="btn btn-sm btn-primary">📥 Insert to Editor</button> ' +
                    '<button onclick="copyText(\\'' + msgId + '\\')" class="btn btn-sm btn-outline-secondary">📋 Copy</button>';
            } catch(e) {
                document.getElementById('loading').textContent = 'Error: ' + e.message;
            }
            
            chat.scrollTop = chat.scrollHeight;
        }
        
        function showPreview(msgId) {
            const content = document.getElementById(msgId).textContent;
            const previewWin = window.open('', '_blank', 'width=800,height=600');
            previewWin.document.write('<html><head><title>Preview</title>' +
                '<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">' +
                '</head><body><div class="container p-4"><pre style="white-space:pre-wrap;">' + content + '</pre></div></body></html>');
        }
        
        function insertToEditor(msgId) {
            const content = document.getElementById(msgId).textContent;
            // Store in localStorage for editor to pick up
            localStorage.setItem('ai_insert_content', content);
            // Open editor in new tab
            window.open('/editor/new?insert=1', '_blank');
        }
        
        function copyText(msgId) {
            const content = document.getElementById(msgId).textContent;
            navigator.clipboard.writeText(content).then(() => {
                alert('Copied to clipboard!');
            });
        }
        
        function clearChat() {
            document.getElementById('chat-history').innerHTML = '<div class="message ai-msg">Chat cleared. Start a new conversation!</div>';
        }
        
        checkModels();
    </script>
</body>
</html>
    """
    return html


@flask_app.route("/editor/<slug>")
def editor(slug):
    if slug == "new":
        initial_md = ""
        slug = "new-post"
    else:
        p = CONTENT_DIR / f"{slug}.qmd"
        if p.exists():
            initial_md = p.read_text(encoding="utf-8")
        else:
            initial_md = ""

    # Check for background images
    assets_dir = BASE_DIR / "assets"
    bg_options = [("none", "No Background")]
    if assets_dir.exists():
        for f in sorted(assets_dir.glob("*.jpg")):
            bg_options.append((f"/assets/{f.name}", f.stem))
        for f in sorted(assets_dir.glob("*.png")):
            bg_options.append((f"/assets/{f.name}", f.stem))

    bg_options_html = "".join(
        [f'<option value="{v}">{l}</option>' for v, l in bg_options]
    )

    # Get image list for insert
    image_list = []
    if assets_dir.exists():
        for f in assets_dir.glob("*"):
            if f.suffix.lower() in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
                image_list.append(f"/assets/{f.name}")
    image_list_json = "['" + "','".join(image_list) + "']" if image_list else "[]"

    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Edit: {slug}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body {{ padding: 15px; background: white; background-size: cover; background-position: center; }}
        #content {{ outline: none; min-height: 70vh; padding: 15px; border: 1px solid #ddd; background: rgba(255,255,255,0.95); }}
        .toolbar {{ padding: 8px; background: #f0f0f0; border: 1px solid #ddd; margin-bottom: 10px; }}
        .status-lamp {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }}
        .status-idle {{ background: #ccc; }}
        .status-success {{ background: #28a745; }}
        .status-error {{ background: #dc3545; }}
        .status-running {{ background: #ffc107; animation: pulse 1s infinite; }}
        @keyframes pulse {{ 0% {{ opacity: 1; }} 50% {{ opacity: 0.5; }} 100% {{ opacity: 1; }} }}
        .bg-select {{ margin-left: 10px; }}
    </style>
</head>
<body>
    <div class="mb-2">
        <a href="/" class="btn btn-outline-secondary btn-sm">← Back</a>
        <input type="text" id="slug" class="form-control" placeholder="slug" value="{slug}" style="display:inline-block;width:200px;">
        <span class="status-lamp status-idle" id="lamp-save"></span>
        <button onclick="saveContent()" class="btn btn-success">Save</button>
        <span class="status-lamp status-idle" id="lamp-preview"></span>
        <button onclick="renderPreview()" class="btn btn-secondary">Preview</button>
        <select id="bg-select" class="form-select form-select-sm" style="display:inline-block;width:auto;" onchange="changeBg(this.value)">
            {bg_options_html}
        </select>
    </div>
    <script>
        function changeBg(val) {{
            if (val === 'none') {{
                document.body.style.backgroundImage = '';
            }} else {{
                document.body.style.backgroundImage = 'url(' + val + ')';
            }}
        }}
        
        // Check for AI insert content
        window.addEventListener('load', function() {{
            const params = new URLSearchParams(window.location.search);
            if (params.get('insert') === '1') {{
                const aiContent = localStorage.getItem('ai_insert_content');
                if (aiContent) {{
                    document.getElementById('content').innerHTML = aiContent;
                    localStorage.removeItem('ai_insert_content');
                    document.getElementById('editor-status').textContent = 'AI content inserted!';
                }}
            }}
        }});
    </script>
        <span id="editor-status" style="margin-left:10px;font-size:12px;color:#666;"></span>
    </div>
    <div class="row">
        <div class="col-md-6">
            <div class="toolbar" style="display:flex;flex-wrap:wrap;gap:3px;">
                <button onclick="format('undo')" class="btn btn-sm btn-outline-secondary" title="Undo">↶</button>
                <button onclick="format('redo')" class="btn btn-sm btn-outline-secondary" title="Redo">↷</button>
                <span style="border-left:1px solid #ccc;margin:0 5px;"></span>
                <button onclick="format('bold')" class="btn btn-sm btn-outline-secondary" title="Bold"><b>B</b></button>
                <button onclick="format('italic')" class="btn btn-sm btn-outline-secondary" title="Italic"><i>I</i></button>
                <button onclick="format('underline')" class="btn btn-sm btn-outline-secondary" title="Underline"><u>U</u></button>
                <button onclick="format('strikethrough')" class="btn btn-sm btn-outline-secondary" title="Strikethrough"><s>S</s></button>
                <button onclick="format('code')" class="btn btn-sm btn-outline-secondary" title="Inline Code">&lt;/&gt;</button>
                <span style="border-left:1px solid #ccc;margin:0 5px;"></span>
                <button onclick="format('formatBlock','h1')" class="btn btn-sm btn-outline-secondary" title="Heading 1">H1</button>
                <button onclick="format('formatBlock','h2')" class="btn btn-sm btn-outline-secondary" title="Heading 2">H2</button>
                <button onclick="format('formatBlock','h3')" class="btn btn-sm btn-outline-secondary" title="Heading 3">H3</button>
                <span style="border-left:1px solid #ccc;margin:0 5px;"></span>
                <button onclick="format('formatBlock','blockquote')" class="btn btn-sm btn-outline-secondary" title="Quote">"</button>
                <button onclick="insertLink()" class="btn btn-sm btn-outline-secondary" title="Link">🔗</button>
                <button onclick="insertImage()" class="btn btn-sm btn-outline-secondary" title="Image">🖼</button>
                <button onclick="format('insertUnorderedList')" class="btn btn-sm btn-outline-secondary" title="Bullet List">•</button>
                <button onclick="format('insertOrderedList')" class="btn btn-sm btn-outline-secondary" title="Numbered List">1.</button>
                <button onclick="insertCheckbox()" class="btn btn-sm btn-outline-secondary" title="Checkbox">☑</button>
                <span style="border-left:1px solid #ccc;margin:0 5px;"></span>
                <button onclick="format('indent')" class="btn btn-sm btn-outline-secondary" title="Indent">→|</button>
                <button onclick="format('outdent')" class="btn btn-sm btn-outline-secondary" title="Outdent">|←</button>
                <button onclick="insertTable()" class="btn btn-sm btn-outline-secondary" title="Table">▦</button>
                <button onclick="format('insertHorizontalRule')" class="btn btn-sm btn-outline-secondary" title="Horizontal Rule">―</button>
                <button onclick="clearContent()" class="btn btn-sm btn-outline-danger" title="Clear">🗑</button>
            </div>
            <div id="content" contenteditable="true">{initial_md.replace("<", "&lt;").replace(">", "&gt;")}</div>
        </div>
        <div class="col-md-6">
            <div id="preview" style="border:1px solid #ddd;min-height:70vh;padding:15px;background:#fafafa;"></div>
        </div>
    </div>
    <script>
        function format(cmd, value=null) {{
            document.execCommand(cmd, false, value);
            document.getElementById('content').focus();
        }}
        
        function insertLink() {{
            const url = prompt('Enter URL:');
            if (url) {{
                document.execCommand('createLink', false, url);
            }}
        }}
        
        function insertImage() {{
            const images = {image_list};
            let options = "Available images:\\n(enter URL below for external)";
            for (const img of images) {{
                options += "\\n" + img;
            }}
            const url = prompt("Enter image URL or select from assets:\\n" + options);
            if (url) {{
                document.execCommand('insertImage', false, url);
            }}
        }}
        
        function insertCheckbox() {{
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox';
            document.execCommand('insertElement', false, checkbox);
            document.getElementById('content').focus();
        }}
        
        function insertTable() {{
            const table = '<table border="1" cellpadding="5" cellspacing="0"><tr><td>Cell 1</td><td>Cell 2</td></tr><tr><td>Cell 3</td><td>Cell 4</td></tr></table><br>';
            document.execCommand('insertHTML', false, table);
            document.getElementById('content').focus();
        }}
        
        function clearContent() {{
            if(confirm('Clear all content?')) {{
                document.getElementById('content').innerHTML = '';
            }}
        }}
        
        function htmlToMd(html) {{
            let md = html;
            md = md.replace(/<h1[^>]*>(.*?)<\\/h1>/gi, '# $1\\n\\n');
            md = md.replace(/<h2[^>]*>(.*?)<\\/h2>/gi, '## $1\\n\\n');
            md = md.replace(/<h3[^>]*>(.*?)<\\/h3>/gi, '### $1\\n\\n');
            md = md.replace(/<b>(.*?)<\\/b>/gi, '**$1**');
            md = md.replace(/<strong>(.*?)<\\/strong>/gi, '**$1**');
            md = md.replace(/<u>(.*?)<\\/u>/gi, '<u>$1</u>');
            md = md.replace(/<s>(.*?)<\\/s>/gi, '~~$1~~');
            md = md.replace(/<strike>(.*?)<\\/strike>/gi, '~~$1~~');
            md = md.replace(/<i>(.*?)<\\/i>/gi, '*$1*');
            md = md.replace(/<em>(.*?)<\\/em>/gi, '*$1*');
            md = md.replace(/<code>(.*?)<\\/code>/gi, '`$1`');
            md = md.replace(/<a[^>]*href="([^"]*)"[^>]*>(.*?)<\\/a>/gi, '[$2]($1)');
            md = md.replace(/<img[^>]*src="([^"]*)"[^>]*>/gi, '![]($1)');
            md = md.replace(/<blockquote[^>]*>(.*?)<\\/blockquote>/gi, '> $1\\n\\n');
            md = md.replace(/<ul[^>]*>(.*?)<\\/ul>/gis, m => m.replace(/<li>(.*?)<\\/li>/gi, '- $1\\n'));
            md = md.replace(/<ol[^>]*>(.*?)<\\/ol>/gis, m => m.replace(/<li>(.*?)<\\/li>/gi, '1. $1\\n'));
            md = md.replace(/<input[^>]*type="checkbox"[^>]*>/gi, '- [ ] ');
            md = md.replace(/<table[^>]*>(.*?)<\\/table>/gis, '\\n$1\\n');
            md = md.replace(/<tr[^>]*>(.*?)<\\/tr>/gis, '$1\\n');
            md = md.replace(/<td[^>]*>(.*?)<\\/td>/gi, '| $1 ');
            md = md.replace(/<th[^>]*>(.*?)<\\/th>/gi, '| $1 ');
            md = md.replace(/<hr\\s*\\/>/gi, '\\n---\\n');
            md = md.replace(/<br\\s*\\/>/gi, '\\n');
            md = md.replace(/<p[^>]*>(.*?)<\\/p>/gi, '$1\\n\\n');
            md = md.replace(/<div[^>]*>(.*?)<\\/div>/gi, '$1\\n');
            md = md.replace(/<[^>]+>/g, '');
            md = md.replace(/&nbsp;/g, ' ');
            md = md.replace(/&lt;/g, '<');
            md = md.replace(/&gt;/g, '>');
            md = md.replace(/&amp;/g, '&');
            return md.trim();
        }}
        
        function mdToHtml(md) {{
            let html = md;
            html = html.replace(/^### (.*)$/gm, '<h3>$1</h3>');
            html = html.replace(/^## (.*)$/gm, '<h2>$1</h2>');
            html = html.replace(/^# (.*)$/gm, '<h1>$1</h1>');
            html = html.replace(/\\*\\*([^*]+)\\*\\*/g, '<strong>$1</strong>');
            html = html.replace(/\\*([^*]+)\\*/g, '<em>$1</em>');
            html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
            html = html.replace(/^> (.*)$/gm, '<blockquote>$1</blockquote>');
            html = html.replace(/^- (.*)$/gm, '<li>$1</li>');
            html = html.replace(/(<li>.*<\\/li>)/s, '<ul>$1</ul>');
            html = html.replace(/\\n/g, '<br>');
            return html;
        }}
        
        function renderPreview() {{
            document.getElementById('lamp-preview').className = 'status-lamp status-running';
            const md = htmlToMd(document.getElementById('content').innerHTML);
            document.getElementById('preview').innerHTML = mdToHtml(md);
            document.getElementById('editor-status').textContent = 'Preview rendered';
            document.getElementById('lamp-preview').className = 'status-lamp status-success';
            setTimeout(() => {{
                document.getElementById('lamp-preview').className = 'status-lamp status-idle';
                document.getElementById('editor-status').textContent = '';
            }}, 2000);
        }}
        
        function saveContent() {{
            document.getElementById('lamp-save').className = 'status-lamp status-running';
            document.getElementById('editor-status').textContent = 'Saving...';
            const slug = document.getElementById('slug').value || 'post-' + Date.now();
            const md = htmlToMd(document.getElementById('content').innerHTML);
            fetch('/save', {{
                method: 'POST',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify({{slug, title: slug, markdown: md}})
            }}).then(r => r.json()).then(j => {{
                if(j.ok) {{
                    document.getElementById('lamp-save').className = 'status-lamp status-success';
                    document.getElementById('editor-status').textContent = 'Saved!';
                }} else {{
                    document.getElementById('lamp-save').className = 'status-lamp status-error';
                    document.getElementById('editor-status').textContent = 'Error: ' + j.error;
                }}
                setTimeout(() => {{
                    document.getElementById('lamp-save').className = 'status-lamp status-idle';
                    document.getElementById('editor-status').textContent = '';
                }}, 3000);
            }}).catch(e => {{
                document.getElementById('lamp-save').className = 'status-lamp status-error';
                document.getElementById('editor-status').textContent = 'Error: ' + e.message;
            }});
        }}
    </script>
</body>
</html>
    """
    return html


@flask_app.route("/save", methods=["POST"])
def save():
    try:
        data = request.get_json(force=True)
        slug = data.get("slug") or f"post-{int(datetime.datetime.now().timestamp())}"
        title = data.get("title") or slug
        md = data.get("markdown") or ""

        meta = {
            "Title": title,
            "Date": datetime.date.today().isoformat(),
            "Draft": False,
        }

        fm_lines = [f"{k}: {v}" for k, v in meta.items()]
        full_md = "---\n" + "\n".join(fm_lines) + "\n---\n\n" + md

        target = CONTENT_DIR / f"{slug}.qmd"
        target.write_text(full_md, encoding="utf-8")

        return jsonify({"ok": True, "path": str(target)})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@flask_app.route("/quarto/render")
def quarto_render():
    try:
        subprocess.run(
            ["quarto", "render"], check=True, cwd=str(BASE_DIR), capture_output=True
        )
        return "<script>alert('Rendered!'); window.location='/';</script>"
    except Exception as e:
        return f"<script>alert('Error: {e}'); window.location='/';</script>"


@flask_app.route("/quarto/publish", methods=["GET", "POST"])
def quarto_publish():
    target = request.args.get("target", "gh-pages")
    try:
        if target == "main":
            subprocess.run(
                ["quarto", "render"],
                check=True,
                cwd=str(BASE_DIR),
                capture_output=True,
            )
            return "<script>alert('Rendered to _site! Push to main manually.'); window.location='/';</script>"
        else:
            subprocess.run(
                ["quarto", "publish", target],
                check=True,
                cwd=str(BASE_DIR),
                capture_output=True,
            )
            return (
                "<script>alert('Published to "
                + target
                + "!'); window.location='/';</script>"
            )
    except Exception as e:
        return f"<script>alert('Error: {e}'); window.location='/';</script>"


def run_flask():
    flask_app.run(port=8765, host="127.0.0.1", debug=False, use_reloader=False)


threading.Thread(target=run_flask, daemon=True).start()

st.set_page_config(page_title="Quarto Editor", layout="wide")
st.title("Quarto CMS")

st.markdown("### Editor")
col_open, col_status = st.columns([2, 1])
with col_open:
    st.info("Click the button below to open the full editor:")
    if st.button("🔗 Open Full Editor"):
        webbrowser.open("http://127.0.0.1:8765")

st.markdown("---")
st.markdown("### Quick Actions")

col1, col2, col3 = st.columns(3)

render_status = st.status("Ready", expanded=False)
render_status.write("Quarto Render: Waiting")

with col1:
    if st.button("▶️ Quarto Render"):
        try:
            render_status.update(label="🔄 Rendering...", state="running")
            subprocess.run(["quarto", "render"], check=True, cwd=str(BASE_DIR))
            render_status.update(label="✅ Rendered", state="complete")
        except Exception as e:
            render_status.update(label=f"❌ Error: {e}", state="error")

col2, col3 = st.columns(2)
with col2:
    target = st.selectbox(
        "Publish Target", ["gh-pages", "main"], key="st_publish_target"
    )

with col3:
    if st.button("🚀 Push (Publish)"):
        try:
            if target == "gh-pages":
                subprocess.run(
                    ["quarto", "publish", "gh-pages"], check=True, cwd=str(BASE_DIR)
                )
                st.success("Published to gh-pages!")
            else:
                subprocess.run(["quarto", "render"], check=True, cwd=str(BASE_DIR))
                st.success("Rendered to _site (push to main manually)")
        except Exception as e:
            st.error(f"Error: {e}")

st.markdown("---")
st.write("📁 Content Tree:")


def get_file_tree(root_dir, prefix="", is_last=True):
    """Recursively get tree structure"""
    items = []
    dirs = sorted(
        [d for d in root_dir.iterdir() if d.is_dir() and not d.name.startswith(".")]
    )
    files = sorted(
        [f for f in root_dir.iterdir() if f.is_file() and not f.name.startswith(".")]
    )

    for i, f in enumerate(files):
        is_last_file = (i == len(files) - 1) and (len(dirs) == 0)
        connector = "└── " if is_last_file else "├── "
        items.append((prefix + connector + f.name, f))

    return items


# Build tree data
tree_data = []
tree_data.append(("📂 content/", None))

for p in sorted(CONTENT_DIR.glob("*.qmd")):
    tree_data.append(("   └── 📄 " + p.name, p))

# Add _site if exists
if (BASE_DIR / "_site").exists():
    tree_data.append(("📂 _site/", None))
    site_files = list((BASE_DIR / "_site").rglob("*"))[:10]  # Limit to 10
    for sf in site_files:
        if sf.is_file():
            tree_data.append(("   └── 📄 " + sf.name, sf))

# Display tree
for item, path in tree_data:
    if path:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.code(item, language=None)
        with col2:
            if path.suffix == ".qmd":
                if st.button(f"📖 {path.stem}", key=f"view_{path.stem}"):
                    webbrowser.open(f"http://127.0.0.1:8765/editor/{path.stem}")
    else:
        st.markdown(f"**{item}**")

st.divider()
if st.button("VM-web-svへ公開（試験用・sbx）"):
    try:
        vm_url = publish_to_vm_web_sv()
        st.success(f"公開しました: {vm_url}")
        st.link_button("VM-web-sv を開く", vm_url)
    except Exception as e:
        st.error(f"VM-web-svへの公開に失敗しました: {e}")
