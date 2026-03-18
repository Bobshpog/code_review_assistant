import { useState, useRef, useCallback } from "react";
import { useStreamingReview } from "./hooks/useStreamingReview";
import { CodeEditor, type CodeEditorHandle } from "./components/CodeEditor";
import { LanguageSelect } from "./components/LanguageSelect";
import { ReviewButton } from "./components/ReviewButton";
import { ReviewStatus } from "./components/ReviewStatus";
import { ErrorBanner } from "./components/ErrorBanner";
import { ScoreBadge } from "./components/ScoreBadge";
import { FindingsList } from "./components/FindingsList";
import { ExportButton } from "./components/ExportButton";
import type { Language } from "./types/review";

function App() {
  const [code, setCode] = useState("");
  const [language, setLanguage] = useState<Language>("python");
  const [codeSnapshot, setCodeSnapshot] = useState("");  // frozen at review time
  const editorRef = useRef<CodeEditorHandle>(null);

  const { findings, agents, agentErrors, summary, toolStats, phase, error, startReview, cancelReview } =
    useStreamingReview();

  const handleReview = useCallback(() => {
    if (code.trim()) {
      setCodeSnapshot(code);  // freeze code before review starts
      startReview(code, language);
    }
  }, [code, language, startReview]);

  const handleLineClick = useCallback((line: number) => {
    editorRef.current?.scrollToLine(line);
  }, []);

  const isReviewing = phase === "tools" || phase === "agents";

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <h1 className="text-2xl font-bold text-gray-900">AI Code Review Assistant</h1>
        <p className="text-sm text-gray-500">Submit code for intelligent, multi-step analysis</p>
      </header>

      <main className="flex flex-col md:flex-row h-[calc(100vh-80px)]">
        {/* Left panel: Editor */}
        <div className="w-full md:w-1/2 p-4 flex flex-col gap-3 border-r border-gray-200">
          <div className="flex items-center gap-3">
            <LanguageSelect value={language} onChange={setLanguage} disabled={isReviewing} />
            <ReviewButton onClick={handleReview} phase={phase} />
            {findings.length > 0 && (
              <ExportButton findings={findings} summary={summary} language={language} codeSnapshot={codeSnapshot} />
            )}
          </div>
          <div className="flex-1 min-h-0">
            <CodeEditor ref={editorRef} value={code} onChange={setCode} language={language} />
          </div>
        </div>

        {/* Right panel: Results */}
        <div className="w-full md:w-1/2 p-4 overflow-y-auto">
          {phase === "idle" && findings.length === 0 && (
            <p className="text-gray-400 text-sm italic mt-8 text-center">
              Paste code and click Review to get started
            </p>
          )}

          <ReviewStatus
            phase={phase}
            toolFindingCount={toolStats?.findings ?? 0}
            toolErrorCount={toolStats?.errors ?? 0}
            agents={agents}
            agentErrors={agentErrors}
          />

          {error && <ErrorBanner error={error} onDismiss={() => cancelReview()} />}

          {summary && <ScoreBadge score={summary.score} summary={summary.summary} />}

          <FindingsList findings={findings} onLineClick={handleLineClick} />
        </div>
      </main>
    </div>
  );
}

export default App;
