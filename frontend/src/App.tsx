function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <h1 className="text-2xl font-bold text-gray-900">AI Code Review Assistant</h1>
        <p className="text-sm text-gray-500">Submit code for intelligent, multi-step analysis</p>
      </header>
      <main className="flex flex-col md:flex-row h-[calc(100vh-80px)]">
        <div className="w-full md:w-1/2 p-4 border-r border-gray-200">
          <p className="text-gray-400">Editor panel (coming soon)</p>
        </div>
        <div className="w-full md:w-1/2 p-4 overflow-y-auto">
          <p className="text-gray-400">Paste code and click Review to get started</p>
        </div>
      </main>
    </div>
  );
}

export default App;
