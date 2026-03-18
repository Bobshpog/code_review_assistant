import { useState, useRef, useCallback } from "react";
import { useStreamingReview } from "./hooks/useStreamingReview";
import { CodeEditor, type CodeEditorHandle } from "./components/CodeEditor";
import { LanguageSelect } from "./components/LanguageSelect";
import { ReviewButton } from "./components/ReviewButton";
import { ReviewStatus } from "./components/ReviewStatus";
import { ErrorBanner } from "./components/ErrorBanner";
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

  const { findings, agents, agentErrors, summary, report, toolStats, phase, error, startReview, cancelReview } =
    useStreamingReview();

  const handleReview = useCallback(() => {
    if (code.trim()) {
      setCodeSnapshot(code);
      setActiveTab("findings");
      startReview(code, language);
    }
  }, [code, language, startReview]);

  const handleLineClick = useCallback((line: number) => {
    editorRef.current?.scrollToLine(line);
  }, []);

  const isReviewing = phase === "tools" || phase === "agents";
  const hasResults = findings.length > 0 || phase !== "idle";

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-xl font-bold text-gray-900 flex items-center gap-2">
            <span className="text-2xl">🔍</span> AI Code Review
          </h1>
        </div>
        <div className="flex items-center gap-2">
          <LanguageSelect value={language} onChange={setLanguage} disabled={isReviewing} />
          <ReviewButton onClick={handleReview} phase={phase} disabled={!code.trim()} />
          {findings.length > 0 && (
            <ExportButton findings={findings} report={report} summary={summary} language={language} codeSnapshot={codeSnapshot} />
          )}
        </div>
      </header>

      {/* Main content */}
      <main className="flex flex-col md:flex-row flex-1 min-h-0">
        {/* Left panel: Editor */}
        <div className="w-full md:w-1/2 flex flex-col border-r border-gray-200">
          <div className="flex-1 min-h-0">
            <CodeEditor ref={editorRef} value={code} onChange={setCode} language={language} />
          </div>
        </div>

        {/* Right panel: Results */}
        <div className="w-full md:w-1/2 flex flex-col min-h-0">
          {/* Empty state */}
          {!hasResults && (
            <div className="flex-1 flex flex-col items-center justify-center text-gray-400 p-8">
              <div className="text-6xl mb-4">📝</div>
              <p className="text-lg font-medium text-gray-500">Ready to review</p>
              <p className="text-sm mt-1">Paste code on the left and click <strong>Review Code</strong></p>
            </div>
          )}

          {hasResults && (
            <>
              {/* Status section */}
              <div className="p-4 pb-2 shrink-0 border-b border-gray-100 bg-white">
                <ReviewStatus
                  phase={phase}
                  toolFindingCount={toolStats?.findings ?? 0}
                  toolErrorCount={toolStats?.errors ?? 0}
                  agents={agents}
                  agentErrors={agentErrors}
                />

                {error && <ErrorBanner error={error} onDismiss={() => cancelReview()} />}
              </div>

              {/* Tabs */}
              <div className="flex border-b border-gray-200 bg-white shrink-0">
                <button
                  onClick={() => setActiveTab("findings")}
                  className={`flex-1 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === "findings"
                      ? "border-blue-500 text-blue-600 bg-blue-50/50"
                      : "border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-50"
                  }`}
                >
                  All Findings
                  {findings.length > 0 && (
                    <span className={`ml-2 px-2 py-0.5 text-xs rounded-full ${
                      activeTab === "findings" ? "bg-blue-100 text-blue-700" : "bg-gray-100 text-gray-600"
                    }`}>
                      {findings.length}
                    </span>
                  )}
                </button>
                <button
                  onClick={() => setActiveTab("report")}
                  className={`flex-1 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === "report"
                      ? "border-blue-500 text-blue-600 bg-blue-50/50"
                      : "border-transparent text-gray-500 hover:text-gray-700 hover:bg-gray-50"
                  }`}
                >
                  Report
                  {report ? (
                    <span className="ml-2 px-2 py-0.5 text-xs rounded-full bg-green-100 text-green-700">
                      ✓ {report.issues.length}
                    </span>
                  ) : phase !== "idle" ? (
                    <span className="ml-2 text-xs text-gray-400 animate-pulse">generating...</span>
                  ) : null}
                </button>
              </div>

              {/* Tab content — scrollable */}
              <div className="flex-1 overflow-y-auto p-4">
                {activeTab === "findings" && (
                  <FindingsList findings={findings} onLineClick={handleLineClick} />
                )}
                {activeTab === "report" && (
                  <ReportView report={report} findings={findings} onLineClick={handleLineClick} />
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
