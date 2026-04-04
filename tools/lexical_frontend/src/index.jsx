import React, {useEffect, useState} from "react";
import {createRoot} from "react-dom/client";
import {LexicalComposer} from "@lexical/react/LexicalComposer";
import {ContentEditable} from "@lexical/react/LexicalContentEditable";
import {RichTextPlugin} from "@lexical/react/LexicalRichTextPlugin";
import {HistoryPlugin} from "@lexical/react/LexicalHistoryPlugin";
import {OnChangePlugin} from "@lexical/react/LexicalOnChangePlugin";
import {useLexicalComposerContext} from "@lexical/react/LexicalComposerContext";
import {TRANSFORMERS, $convertFromMarkdownString, $convertToMarkdownString} from "@lexical/markdown";
import {$getRoot, $getSelection, $isRangeSelection, FORMAT_TEXT_COMMAND, $createParagraphNode, $createTextNode} from "lexical";

const editorConfig = {
  namespace: "QuartoEditor",
  onError(error) { console.error(error); }
};

function ToolbarPlugin() {
  const [editor] = useLexicalComposerContext();
  const [isBold, setIsBold] = useState(false);
  const [isItalic, setIsItalic] = useState(false);

  useEffect(() => {
    return editor.registerUpdateListener(({editorState}) => {
      editorState.read(() => {
        const selection = $getSelection();
        if ($isRangeSelection(selection)) {
          setIsBold(selection.hasFormat("bold"));
          setIsItalic(selection.hasFormat("italic"));
        }
      });
    });
  }, [editor]);

  const insertCallout = () => {
    editor.update(() => {
      const root = $getRoot();
      const paragraph = $createParagraphNode();
      paragraph.append($createTextNode("::: callout\nCallout text here\n:::"));
      root.append(paragraph);
    });
  };

  const insertDiagram = () => {
    editor.update(() => {
      const root = $getRoot();
      const paragraph = $createParagraphNode();
      paragraph.append($createTextNode("::: diagram\ngraph TD\nA-->B\n:::"));
      root.append(paragraph);
    });
  };

  return (
    <div style={{padding: "8px", borderBottom: "1px solid #ddd", background: "#f5f5f5"}}>
      <button onClick={() => editor.dispatchCommand(FORMAT_TEXT_COMMAND, "bold")}
              style={{fontWeight: isBold ? "bold" : "normal", marginRight: "4px"}}>B</button>
      <button onClick={() => editor.dispatchCommand(FORMAT_TEXT_COMMAND, "italic")}
              style={{fontStyle: isItalic ? "italic" : "normal", marginRight: "4px"}}>I</button>
      <button onClick={insertCallout} style={{marginRight: "4px"}}>Callout</button>
      <button onClick={insertDiagram}>Diagram</button>
    </div>
  );
}

function EditorApp() {
  const [editor] = useLexicalComposerContext();
  const [markdown, setMarkdown] = useState("");
  const [slug, setSlug] = useState("new-post");
  const [title, setTitle] = useState("");

  useEffect(() => {
    const initial = window.__INITIAL_MD__ || "";
    if (initial && editor) {
      const parser = new DOMParser();
      const doc = parser.parseFromString(initial, "text/html");
      const textContent = doc.body.textContent || "";
      editor.update(() => {
        $convertFromMarkdownString(textContent, TRANSFORMERS);
      });
    }
  }, [editor]);

  const onChange = (editorState) => {
    editorState.read(() => {
      try {
        const md = $convertToMarkdownString(editorState, TRANSFORMERS);
        setMarkdown(md);
      } catch (e) {
        console.error("Markdown conversion error:", e);
      }
    });
  };

  const doSave = async () => {
    const currentMd = markdown || "";
    const payload = { slug, title, markdown: currentMd };
    try {
      const res = await fetch("http://127.0.0.1:8765/save", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(payload)
      });
      const j = await res.json();
      if (j.ok) {
        alert("Saved!");
      } else {
        alert("Save failed: " + (j.error || "Unknown error"));
      }
    } catch (e) {
      alert("Save request failed: " + e.message);
    }
  };

  return (
    <div style={{padding: "10px", fontFamily: "Arial, sans-serif"}}>
      <div style={{marginBottom: "10px", padding: "10px", background: "#fafafa", borderRadius: "4px"}}>
        <input
          id="lexical-slug"
          placeholder="slug"
          value={slug}
          onChange={(e) => setSlug(e.target.value)}
          style={{marginRight: "8px", padding: "6px", border: "1px solid #ccc", borderRadius: "4px"}}
        />
        <input
          id="lexical-title"
          placeholder="Title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          style={{marginRight: "8px", padding: "6px", border: "1px solid #ccc", borderRadius: "4px"}}
        />
        <button
          onClick={doSave}
          style={{padding: "6px 12px", background: "#4CAF50", color: "white", border: "none", borderRadius: "4px", cursor: "pointer"}}
        >
          Save
        </button>
      </div>
      <LexicalComposer initialConfig={editorConfig}>
        <ToolbarPlugin />
        <div style={{border: "1px solid #ddd", minHeight: "400px", padding: "10px", background: "white"}}>
          <RichTextPlugin
            contentEditable={<ContentEditable style={{outline: "none", minHeight: "380px"}} />}
            placeholder={<div style={{color: "#999", position: "absolute", top: "10px", left: "10px"}}>Start writing...</div>}
          />
          <HistoryPlugin />
          <OnChangePlugin onChange={onChange} />
        </div>
      </LexicalComposer>
    </div>
  );
}

const container = document.getElementById("root");
const root = createRoot(container);
root.render(<EditorApp />);
