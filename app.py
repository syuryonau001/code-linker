#!/usr/bin/env python3
"""Single-file code sharing app for Render."""

import base64
import json
import os
import re
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_CODE_BYTES = 1024 * 1024
MAX_TOKEN_LENGTH = 48 * 1024
LANGUAGES = {
    "plain",
    "python",
    "javascript",
    "typescript",
    "html",
    "css",
    "json",
    "bash",
    "go",
    "rust",
    "java",
    "c",
    "cpp",
}

PAGE = r"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#10131b">
  <title>CodeDrop — コードをリンクで共有</title>
  <style>
    :root{color-scheme:dark;--bg:#10131b;--panel:#171b26;--line:#272d3c;--text:#e8ebf3;--muted:#9299aa;--accent:#a9f06b;--blue:#8eb8ff}
    *{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -30%,#222c3d 0,transparent 58%),var(--bg);color:var(--text);font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;min-height:100vh}
    .wrap{width:min(1040px,calc(100% - 36px));margin:0 auto;padding:52px 0 42px}.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:48px}
    .brand{display:flex;gap:11px;align-items:center;font-size:17px;font-weight:750;letter-spacing:-.4px}.mark{width:34px;height:34px;border-radius:10px;background:var(--accent);color:#15200f;display:grid;place-items:center;font:800 17px ui-monospace,monospace}
    .tag{font-size:12px;color:var(--muted);border:1px solid var(--line);padding:6px 10px;border-radius:20px}
    h1{font-size:clamp(34px,6vw,54px);line-height:1.08;letter-spacing:-2.3px;margin:0 0 14px;font-weight:760}.hero p{margin:0;color:var(--muted);font-size:16px}.hero{margin:0 0 34px}
    .card{border:1px solid var(--line);border-radius:14px;background:rgba(23,27,38,.94);overflow:hidden;box-shadow:0 24px 70px #0003}
    .toolbar{display:flex;align-items:center;gap:12px;padding:12px 14px;border-bottom:1px solid var(--line);flex-wrap:wrap}
    select{background:#202532;border:1px solid #303747;color:var(--text);border-radius:7px;padding:8px 11px;font:inherit;font-size:13px;outline:none}
    .file-label{color:var(--muted);font:12px ui-monospace,SFMono-Regular,monospace}.spacer{flex:1}
    button{border:0;border-radius:8px;padding:9px 14px;font:650 13px inherit;cursor:pointer;transition:transform .12s,filter .12s}
    button:hover{filter:brightness(1.08);transform:translateY(-1px)}button:disabled{opacity:.55;cursor:wait;transform:none}
    .copy{background:#252b39;color:var(--text);border:1px solid #353d4e}.save{background:var(--accent);color:#18210f}
    .run{background:#242d44;color:#a8c6ff;border:1px solid #374665}
    .editor{display:flex;min-height:380px;background:#12151d}.gutter{user-select:none;text-align:right;padding:18px 13px 18px 14px;color:#596174;border-right:1px solid #202532;font:13px/1.65 ui-monospace,SFMono-Regular,monospace;white-space:pre}
    textarea{width:100%;resize:vertical;min-height:380px;background:transparent;color:#d9e2f5;border:0;outline:0;padding:18px 20px;font:13px/1.65 ui-monospace,SFMono-Regular,monospace;tab-size:2;white-space:pre;overflow:auto}
    .footer{display:flex;justify-content:space-between;gap:10px;color:#777f92;font-size:12px;padding:10px 15px;border-top:1px solid var(--line)}
    .run-panel{display:none;margin-top:16px;border:1px solid var(--line);border-radius:12px;background:var(--panel);overflow:hidden}.run-panel.show{display:block}.run-heading{display:flex;justify-content:space-between;padding:11px 14px;color:var(--muted);font-size:12px;border-bottom:1px solid var(--line)}.run-output{display:none;max-height:220px;overflow:auto;margin:0;padding:12px 14px;background:#10131b;color:#d8e2f4;font:12px/1.6 ui-monospace,SFMono-Regular,monospace;white-space:pre-wrap;overflow-wrap:anywhere}.run-output.show{display:block}.run-output .output-error{color:#ff9797}.run-output .output-warn{color:#f4d28c}iframe.preview{display:none;width:100%;height:340px;border:0;background:#fff}iframe.preview.show{display:block}
    .result{display:none;margin-top:16px;padding:16px;border:1px solid #39452d;border-radius:12px;background:#171e16}.result.show{display:block}.result-title{font-size:13px;color:var(--accent);font-weight:700;margin-bottom:9px}
    .url-row{display:flex;gap:8px}.url{flex:1;min-width:0;background:#10150f;border:1px solid #303c29;border-radius:7px;color:#d5eac5;padding:10px 12px;font:12px ui-monospace,monospace;overflow:auto;white-space:nowrap}
    .note{color:var(--muted);font-size:12px;margin:22px 2px 0}.notice{min-height:20px;color:#f1a4a4;font-size:13px;margin:10px 2px 0}
    @media(max-width:600px){.wrap{padding-top:28px}.top{margin-bottom:35px}.tag{display:none}.editor,textarea{min-height:330px}.url-row{flex-direction:column}.url{width:100%}}
  </style>
</head>
<body>
  <main class="wrap">
    <header class="top"><div class="brand"><div class="mark">&lt;/&gt;</div>CodeDrop</div><div class="tag">シンプルなコード共有</div></header>
    <section class="hero"><h1>コードを、<br>リンクひとつで。</h1><p>書いて保存するだけ。すぐに共有できるURLができます。</p></section>
    <section class="card" aria-label="コードエディター">
      <div class="toolbar">
        <select id="language" aria-label="言語">
          <option value="plain">Plain text</option><option value="python">Python</option><option value="javascript">JavaScript</option><option value="typescript">TypeScript</option><option value="html">HTML</option><option value="css">CSS</option><option value="json">JSON</option><option value="bash">Bash</option><option value="go">Go</option><option value="rust">Rust</option><option value="java">Java</option><option value="c">C</option><option value="cpp">C++</option>
        </select>
        <span class="file-label" id="filename">untitled.txt</span><span class="spacer"></span>
        <button class="run" id="run" type="button">▶ 実行</button><button class="copy" id="copy" type="button">URLをコピー</button><button class="save" id="save" type="button">リンクを作成 ↗</button>
      </div>
      <div class="editor"><div class="gutter" id="gutter">1</div><textarea id="code" spellcheck="false" aria-label="コード" placeholder="// ここにコードを書く"></textarea></div>
      <div class="footer"><span id="status">準備完了</span><span id="count">0 bytes</span></div>
    </section>
    <section class="run-panel" id="run-panel" aria-label="実行結果">
      <div class="run-heading"><span>実行結果 / プレビュー</span><span id="run-status">待機中</span></div>
      <pre class="run-output" id="run-output"></pre>
      <iframe class="preview" id="preview" title="コードの実行結果" sandbox="allow-scripts"></iframe>
    </section>
    <div class="notice" id="notice" role="status"></div>
    <section class="result" id="result"><div class="result-title">共有リンクを作成しました</div><div class="url-row"><input class="url" id="url" readonly aria-label="共有URL"><button class="copy" id="copy-result" type="button">コピー</button></div></section>
    <p class="note">コードはURLに圧縮して含まれます。リンクを知っている人はコードを閲覧できます。最大1 MB。大きなコードのURLは非常に長くなります。</p>
  </main>
  <script>
    const code = document.querySelector("#code");
    const language = document.querySelector("#language");
    const gutter = document.querySelector("#gutter");
    const notice = document.querySelector("#notice");
    const result = document.querySelector("#result");
    const saveButton = document.querySelector("#save");
    const runButton = document.querySelector("#run");
    const runPanel = document.querySelector("#run-panel");
    const runOutput = document.querySelector("#run-output");
    const preview = document.querySelector("#preview");
    const encoder = new TextEncoder();
    const maxCodeBytes = 1024 * 1024;
    const validLanguages = new Set(["plain","python","javascript","typescript","html","css","json","bash","go","rust","java","c","cpp"]);
    function updateEditor() {
      const lines = code.value.split("\n").length;
      const visibleLines = Math.min(lines, 10000);
      gutter.textContent = Array.from({length: visibleLines}, (_, i) => i + 1).join("\n") + (lines > visibleLines ? "\n…" : "");
      document.querySelector("#count").textContent = `${encoder.encode(code.value).length.toLocaleString()} bytes`;
      const ext = {plain:"txt",python:"py",javascript:"js",typescript:"ts",html:"html",css:"css",json:"json",bash:"sh",go:"go",rust:"rs",java:"java",c:"c",cpp:"cpp"};
      document.querySelector("#filename").textContent = `untitled.${ext[language.value] || "txt"}`;
    }
    code.addEventListener("input", updateEditor);
    language.addEventListener("change", updateEditor);
    code.addEventListener("scroll", () => { gutter.scrollTop = code.scrollTop; });
    async function copyUrl(value) {
      try { await navigator.clipboard.writeText(value); }
      catch {
        const field = document.createElement("textarea"); field.value = value; document.body.append(field); field.select();
        document.execCommand("copy"); field.remove();
      }
      notice.style.color = "#a9f06b"; notice.textContent = "URLをコピーしました";
      setTimeout(() => { notice.textContent = ""; }, 2200);
    }
    document.querySelector("#copy").addEventListener("click", () => {
      const value = document.querySelector("#url").value;
      if (value) copyUrl(value); else { notice.style.color = "#f1a4a4"; notice.textContent = "先にリンクを作成してください"; }
    });
    document.querySelector("#copy-result").addEventListener("click", () => copyUrl(document.querySelector("#url").value));
    function safeDocument(source, policy) {
      const meta = `<meta http-equiv="Content-Security-Policy" content="${policy}">`;
      const doctype = source.match(/^\s*<!doctype\b[^>]*>/i);
      return doctype ? source.slice(0, doctype[0].length) + meta + source.slice(doctype[0].length) : meta + source;
    }
    function appendOutput(kind, text) {
      const line = document.createElement("div");
      line.className = `output-${kind}`;
      line.textContent = text;
      runOutput.appendChild(line);
    }
    window.addEventListener("message", event => {
      if (event.source !== preview.contentWindow || event.data?.channel !== "codedrop-runner" || event.data.runId !== currentRunId) return;
      if (outputLines >= 100) return;
      outputLines++;
      appendOutput(event.data.kind || "log", String(event.data.text || "").slice(0, 2000));
      if (event.data.kind === "status") document.querySelector("#run-status").textContent = event.data.text;
    });
    let currentRunId = "";
    let outputLines = 0;
    runButton.addEventListener("click", () => {
      runPanel.classList.add("show");
      runOutput.textContent = "";
      runOutput.classList.remove("show");
      preview.classList.remove("show");
      outputLines = 0;
      const source = code.value;
      if (language.value === "html") {
        preview.srcdoc = safeDocument(source, "default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; frame-src 'none'; object-src 'none'; form-action 'none'; base-uri 'none'");
        preview.classList.add("show");
        document.querySelector("#run-status").textContent = "HTMLプレビュー";
        return;
      }
      if (language.value === "css") {
        const style = source.replace(/<\/style/gi, "<\\/style");
        preview.srcdoc = safeDocument(`<style>${style}</style><main><h1>CSS プレビュー</h1><p>ここにスタイルが適用されます。</p><button>Sample button</button></main>`, "default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; frame-src 'none'; object-src 'none'; form-action 'none'; base-uri 'none'");
        preview.classList.add("show");
        document.querySelector("#run-status").textContent = "CSSプレビュー";
        return;
      }
      if (language.value !== "javascript") {
        runOutput.classList.add("show");
        appendOutput("error", "実行できるのは HTML / CSS / JavaScript です。");
        document.querySelector("#run-status").textContent = "未対応の言語";
        return;
      }
      currentRunId = `${Date.now()}-${Math.random()}`;
      const workerSource = `let count=0;const emit=(kind,args)=>{if(count>=100)return;count++;const text=args.map(value=>{if(typeof value==="string")return value;try{return JSON.stringify(value)??String(value)}catch{return String(value)}}).join(" ").slice(0,2000);self.postMessage({kind,text})};globalThis.console={log:(...args)=>emit("log",args),info:(...args)=>emit("log",args),warn:(...args)=>emit("warn",args),error:(...args)=>emit("error",args)};(async function(){let failed=false;try{${source}\n}catch(error){failed=true;emit("error",[error?.stack||error])}finally{self.postMessage({kind:"status",text:failed?"実行エラー":"実行完了"})}})();`;
      const workerJson = JSON.stringify(workerSource).replace(/</g, "\\u003c");
      const runIdJson = JSON.stringify(currentRunId);
      const runner = `<script>(()=>{const runId=${runIdJson};const send=(kind,text)=>parent.postMessage({channel:"codedrop-runner",runId,kind,text},"*");let worker;let finished=false;const timer=setTimeout(()=>{if(!finished){worker?.terminate();send("error","実行を3秒で停止しました");send("status","タイムアウト")}},3000);try{worker=new Worker(URL.createObjectURL(new Blob([${workerJson}],{type:"text/javascript"})));worker.onmessage=event=>{if(event.data?.kind==="status"){finished=true;clearTimeout(timer);worker.terminate()}send(event.data?.kind||"log",event.data?.text||"")};worker.onerror=event=>{event.preventDefault();finished=true;clearTimeout(timer);worker.terminate();send("error",event.message||"Worker error");send("status","実行エラー")}}catch(error){finished=true;clearTimeout(timer);send("error",error.message);send("status","実行エラー")}})()<\/script>`;
      runOutput.classList.add("show");
      preview.srcdoc = safeDocument(`<p>JavaScriptを隔離されたWorkerで実行します。出力は上に表示されます。</p>${runner}`, "default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'none'; worker-src blob:; frame-src 'none'; object-src 'none'; form-action 'none'; base-uri 'none'");
      preview.classList.add("show");
      document.querySelector("#run-status").textContent = "実行中（最大3秒）";
    });
    async function compress(bytes) {
      const stream = new Blob([bytes]).stream().pipeThrough(new CompressionStream("deflate"));
      return new Uint8Array(await new Response(stream).arrayBuffer());
    }
    async function decompress(bytes) {
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate"));
      return new Uint8Array(await new Response(stream).arrayBuffer());
    }
    function toBase64Url(bytes) {
      let binary = "";
      for (let offset = 0; offset < bytes.length; offset += 0x8000) {
        binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
      }
      return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
    }
    function fromBase64Url(value) {
      if (!/^[A-Za-z0-9_-]+$/.test(value) || value.length > 2 * 1024 * 1024) throw new Error("共有リンクが無効です");
      const binary = atob(value.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - value.length % 4) % 4));
      return Uint8Array.from(binary, character => character.charCodeAt(0));
    }
    saveButton.addEventListener("click", async () => {
      notice.textContent = ""; saveButton.disabled = true; saveButton.textContent = "作成中…";
      try {
        const bytes = encoder.encode(code.value);
        if (bytes.length > maxCodeBytes) throw new Error("コードは1 MB以内にしてください");
        const packed = await compress(bytes);
        const id = `${language.value}.${toBase64Url(packed)}`;
        const link = `${location.origin}/#${id}`;
        if (link.length > 2 * 1024 * 1024) throw new Error("URLが長すぎて共有できません");
        history.replaceState(null, "", `/#${id}`);
        document.querySelector("#url").value = link; result.classList.add("show");
        document.querySelector("#status").textContent = "共有リンクを作成しました";
      } catch (error) {
        notice.style.color = "#f1a4a4"; notice.textContent = error.message;
      } finally { saveButton.disabled = false; saveButton.textContent = "リンクを作成 ↗"; }
    });
    async function loadSharedCode() {
      const id = location.hash.slice(1);
      if (!id) {
        const legacyId = location.pathname.slice(1);
        if (!legacyId) { updateEditor(); return; }
        if (legacyId.length > 48 * 1024 || legacyId.includes("/")) { notice.textContent = "この共有リンクは無効です"; return; }
        try {
          const response = await fetch(`/api/${encodeURIComponent(legacyId)}`);
          const data = await response.json();
          if (!response.ok) throw new Error(data.error || "リンクを読み込めませんでした");
          code.value = data.code; language.value = data.language; updateEditor();
          document.querySelector("#url").value = location.href; result.classList.add("show");
          document.querySelector("#status").textContent = "共有されたコードを表示中";
        } catch (error) { notice.textContent = error.message; }
        return;
      }
      try {
        const separator = id.indexOf(".");
        const sharedLanguage = id.slice(0, separator);
        if (separator < 1 || !validLanguages.has(sharedLanguage)) throw new Error("共有リンクが無効です");
        const raw = await decompress(fromBase64Url(id.slice(separator + 1)));
        if (raw.length > maxCodeBytes) throw new Error("共有コードが大きすぎます");
        code.value = new TextDecoder("utf-8", {fatal:true}).decode(raw);
        language.value = sharedLanguage; updateEditor();
        document.querySelector("#url").value = location.href; result.classList.add("show");
        document.querySelector("#status").textContent = "共有されたコードを表示中";
      } catch (error) { notice.textContent = error.message; }
    }
    document.addEventListener("keydown", event => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") { event.preventDefault(); saveButton.click(); }
    });
    loadSharedCode();
  </script>
</body>
</html>
"""


def decode_share(token):
    if not token or len(token) > MAX_TOKEN_LENGTH or not re.fullmatch(r"[A-Za-z0-9_-]+", token):
        raise ValueError("Invalid link")
    compressed = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
    decompressor = zlib.decompressobj()
    raw = decompressor.decompress(compressed, MAX_CODE_BYTES + 1024)
    if len(raw) > MAX_CODE_BYTES + 1024 or decompressor.unconsumed_tail or not decompressor.eof:
        raise ValueError("Invalid or oversized link")
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("code"), str):
        raise ValueError("Invalid link data")
    code = payload["code"]
    language = payload.get("language", "plain")
    if (
        len(code.encode("utf-8")) > MAX_CODE_BYTES
        or not isinstance(language, str)
        or language not in LANGUAGES
    ):
        raise ValueError("Invalid or oversized link")
    return {"code": code, "language": language}


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, body, content_type):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; worker-src blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.send_body(status, json.dumps(payload, ensure_ascii=False), "application/json; charset=utf-8")

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/":
            self.send_body(200, PAGE, "text/html; charset=utf-8")
            return
        if path.startswith("/api/"):
            try:
                self.send_json(200, decode_share(path[len("/api/"):]))
            except (ValueError, UnicodeError, json.JSONDecodeError, zlib.error):
                self.send_json(404, {"error": "共有リンクが無効か、読み込めません"})
            return
        if re.fullmatch(r"/[A-Za-z0-9_-]{1,49152}", path):
            self.send_body(200, PAGE, "text/html; charset=utf-8")
            return
        self.send_json(404, {"error": "ページが見つかりません"})

    def log_message(self, format_string, *args):
        print("%s - %s" % (self.address_string(), format_string % args), flush=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
