import { useState, useRef, useCallback } from "react";
import { useStreamingReview } from "./hooks/useStreamingReview";
import { CodeEditor, type CodeEditorHandle } from "./components/CodeEditor";
import { LanguageSelect } from "./components/LanguageSelect";
import { ReviewButton } from "./components/ReviewButton";
import { ReviewStatus } from "./components/ReviewStatus";
import { ErrorBanner } from "./components/ErrorBanner";
import { ScoreBadge } from "./components/ScoreBadge";
import { FindingsList } from "./components/FindingsList";
import { ReportView } from "./components/ReportView";
import { ExportButton } from "./components/ExportButton";
import type { Language } from "./types/review";

type Tab = "findings" | "report";

function App() {
  const [code, setCode] = useState("");
  const [language, setLanguage] = useState<Language>("python");
  const [codeSnapshot, setCodeSnapshot] = useState("");
  const [activeTab, setActiveTab] = useState<Tab>("findings");
  const editorRef = useRef<CodeEditorHandle>(null);

  const { findings, agents, agentErrors, summary, toolStats, phase, error, startReview, cancelReview } =
    useStreamingReview();

  const handleReview = useCallback(() => {
    if (code.trim()) {
      setCodeSnapshot(code);
      setActiveTab("findings"); // start on findings tab to see progressive updates
      startReview(code, language);
    }
  }, [code, language, startReview]);

  const handleLineClick = useCallback((line: number) => {
    editorRef.current?.scrollToLine(line);
  }, []);

  const isReviewing = phase === "tools" || phase === "agents";
  const isComplete = phase === "done";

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
        <div className="w-full md:w-1/2 flex flex-col">
          {/* Pipeline status — always at top */}
          <div className="p-4 pb-0">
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
          </div>

          {/* Tabs — only show when there are findings */}
          {(findings.length > 0 || phase !== "idle") && (
            <>
              <div className="flex border-b border-gray-200 px-4">
                <button
                  onClick={() => setActiveTab("findings")}
                  className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === "findings"
                      ? "border-blue-500 text-blue-600"
                      : "border-transparent text-gray-500 hover:text-gray-700"
                  }`}
                >
                  All Findings
                  {findings.length > 0 && (
                    <span className="ml-1.5 px-1.5 py-0.5 text-xs rounded-full bg-gray-100">
                      {findings.length}
                    </span>
                  )}
                </button>
                <button
                  onClick={() => setActiveTab("report")}
                  className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === "report"
                      ? "border-blue-500 text-blue-600"
                      : "border-transparent text-gray-500 hover:text-gray-700"
                  }`}
                >
                  Report
                  {isComplete && <span className="ml-1.5 text-green-500 text-xs">✓</span>}
                  {!isComplete && phase !== "idle" && (
                    <span className="ml-1.5 text-gray-400 text-xs">pending</span>
                  )}
                </button>
              </div>

              {/* Tab content */}
              <div className="flex-1 overflow-y-auto p-4">
                {activeTab === "findings" && (
                  <FindingsList findings={findings} onLineClick={handleLineClick} />
                )}
                {activeTab === "report" && (
                  <ReportView findings={findings} onLineClick={handleLineClick} isComplete={isComplete} />
                )}
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
