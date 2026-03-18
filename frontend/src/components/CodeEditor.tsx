import { useEffect, useRef, useImperativeHandle, forwardRef } from "react";
import { EditorView, basicSetup } from "codemirror";
import { EditorState } from "@codemirror/state";
import { python } from "@codemirror/lang-python";
import { javascript } from "@codemirror/lang-javascript";
import { java } from "@codemirror/lang-java";
import type { Language } from "../types/review";

const LANG_EXTENSIONS: Record<Language, () => ReturnType<typeof python>> = {
  python: () => python(),
  typescript: () => javascript({ typescript: true }),
  java: () => java(),
};

export interface CodeEditorHandle {
  scrollToLine: (line: number) => void;
}

interface CodeEditorProps {
  value: string;
  onChange: (value: string) => void;
  language: Language;
}

export const CodeEditor = forwardRef<CodeEditorHandle, CodeEditorProps>(
  ({ value, onChange, language }, ref) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const viewRef = useRef<EditorView | null>(null);

    useImperativeHandle(ref, () => ({
      scrollToLine: (line: number) => {
        const view = viewRef.current;
        if (!view) return;
        try {
          const lineInfo = view.state.doc.line(line);
          view.dispatch({
            selection: { anchor: lineInfo.from },
            effects: EditorView.scrollIntoView(lineInfo.from, { y: "center" }),
          });
        } catch {
          // Invalid line number
        }
      },
    }));

    useEffect(() => {
      if (!containerRef.current) return;

      const langExt = LANG_EXTENSIONS[language]();
      const state = EditorState.create({
        doc: value,
        extensions: [
          basicSetup,
          langExt,
          EditorView.updateListener.of((update) => {
            if (update.docChanged) {
              onChange(update.state.doc.toString());
            }
          }),
        ],
      });

      const view = new EditorView({ state, parent: containerRef.current });
      viewRef.current = view;

      return () => {
        view.destroy();
        viewRef.current = null;
      };
    // Re-create editor when language changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [language]);

    return <div ref={containerRef} className="h-full border border-gray-300 rounded-lg overflow-hidden" />;
  }
);

CodeEditor.displayName = "CodeEditor";
