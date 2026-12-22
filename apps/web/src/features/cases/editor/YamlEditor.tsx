import { useEffect, useRef, useState } from "react";

import { useTheme } from "../../../app/theme";

const isTestEnvironment = import.meta.env.MODE === "test";

interface MonacoEditorLike {
  dispose: () => void;
  getValue: () => string;
  setValue: (value: string) => void;
  updateOptions: (options: Record<string, unknown>) => void;
  onDidChangeModelContent: (listener: () => void) => void;
}

interface MonacoModuleLike {
  editor: {
    create: (container: HTMLElement, options: Record<string, unknown>) => unknown;
    setTheme: (themeName: string) => void;
  };
}

export function YamlEditor({
  value,
  onChange,
  readOnly = false,
}: {
  value: string;
  onChange: (text: string) => void;
  readOnly?: boolean;
}) {
  const { theme } = useTheme();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const editorRef = useRef<MonacoEditorLike | null>(null);
  const monacoRef = useRef<MonacoModuleLike | null>(null);
  const valueRef = useRef(value);
  const onChangeRef = useRef(onChange);
  const themeRef = useRef(theme);
  const readOnlyRef = useRef(readOnly);
  const [fallback, setFallback] = useState(isTestEnvironment);
  const [buffer, setBuffer] = useState(value);

  valueRef.current = value;
  onChangeRef.current = onChange;
  themeRef.current = theme;
  readOnlyRef.current = readOnly;

  useEffect(() => {
    if (fallback || containerRef.current === null) {
      return;
    }
    let disposed = false;
    void (async () => {
      try {
        const { loadMonaco } = await import("./monaco-setup");
        const monaco = (await loadMonaco()) as unknown as MonacoModuleLike;
        if (disposed || containerRef.current === null) {
          return;
        }
        monacoRef.current = monaco;
        const monacoTheme = themeRef.current === "light" ? "vs" : "vs-dark";
        monaco.editor.setTheme(monacoTheme);
        const editor = monaco.editor.create(containerRef.current, {
          value: valueRef.current,
          language: "yaml",
          theme: monacoTheme,
          automaticLayout: true,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          fontSize: 13,
          lineHeight: 20,
          padding: { top: 10, bottom: 10 },
          readOnly: readOnlyRef.current,
        }) as MonacoEditorLike;
        editorRef.current = editor;
        editor.onDidChangeModelContent(() => onChangeRef.current(editor.getValue()));
      } catch {
        setFallback(true);
      }
    })();
    return () => {
      disposed = true;
      editorRef.current?.dispose();
      editorRef.current = null;
    };
  }, [fallback]);

  useEffect(() => {
    monacoRef.current?.editor.setTheme(theme === "light" ? "vs" : "vs-dark");
  }, [theme]);

  useEffect(() => {
    const editor = editorRef.current;
    if (editor !== null && editor.getValue() !== value) {
      editor.setValue(value);
    }
  }, [value]);

  useEffect(() => {
    editorRef.current?.updateOptions({ readOnly });
  }, [readOnly]);

  useEffect(() => {
    setBuffer(value);
  }, [value]);

  if (fallback) {
    return (
      <textarea
        aria-label="YAML"
        className="yaml-editor yaml-editor--fallback"
        readOnly={readOnly}
        value={buffer}
        onChange={(event) => {
          if (readOnly) {
            return;
          }
          setBuffer(event.target.value);
          onChange(event.target.value);
        }}
      />
    );
  }
  return <div aria-label="YAML" className="yaml-editor" ref={containerRef} />;
}
