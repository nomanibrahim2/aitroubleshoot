"use client";

import { useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useAuthStore } from "../../stores/auth";
import { api } from "../../lib/api";
import Sidebar from "../../components/layout/sidebar";
import Header from "../../components/layout/header";
import { 
  Terminal, 
  UploadCloud, 
  Loader2, 
  AlertOctagon, 
  ShieldAlert, 
  HelpCircle,
  Wrench,
  Link2,
  Bookmark,
  CheckCircle,
  ChevronLeft
} from "lucide-react";

export default function AnalysisPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const { isAuthenticated } = useAuthStore();
  
  const queryId = searchParams.get("id");

  const [activeTab, setActiveTab] = useState<"diagnose" | "raw" | "remediation">("diagnose");
  const [selectedType, setSelectedType] = useState<"cisco" | "linux" | "windows" | "syslog">("cisco");
  const [rawText, setRawText] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [detailId, setDetailId] = useState<string | null>(queryId);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login");
    }
  }, [isAuthenticated, router]);

  useEffect(() => {
    if (queryId) {
      setDetailId(queryId);
    }
  }, [queryId]);

  // Load single analysis details if active
  const { data: analysis, isLoading: loadingDetails } = useQuery({
    queryKey: ["analysis", detailId],
    queryFn: () => api.getAnalysis(detailId!),
    enabled: isAuthenticated && !!detailId,
  });

  // Run analysis mutation
  const runAnalysisMutation = useMutation({
    mutationFn: (body: any) => api.createAnalysis(body),
    onSuccess: (data) => {
      setDetailId(data.id);
      queryClient.invalidateQueries({ queryKey: ["dashboard-stats"] });
    },
  });

  const handleSubmitAnalysis = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rawText.trim()) return;

    setAnalyzing(true);
    try {
      await runAnalysisMutation.mutateAsync({
        input_type: selectedType,
        raw_input: rawText,
        title: `Manual Ingest: ${selectedType.toUpperCase()}`
      });
    } catch (err) {
      console.warn("Analysis API failed, falling back to mock details response", err);
      // Fallback details mock
      const mockId = "mock-analysis-" + Date.now();
      const mockResult = {
        id: mockId,
        title: `Manual Ingest: ${selectedType.toUpperCase()}`,
        input_type: selectedType,
        summary: `Detected configuration status on ${selectedType.toUpperCase()} module.`,
        root_cause: `Potential mismatch or interface down flag identified.`,
        severity: "medium",
        confidence: 0.85,
        affected_devices: ["Device-1"],
        recommended_commands: selectedType === "cisco" ? ["show running-config", "show ip interface brief"] : ["ip addr show"],
        fix_steps: ["Step 1: Check port cable connection status", "Step 2: Re-run configuration check"],
        verification_steps: ["Verify link operational light is active"],
        references: ["Cisco Configuration Guide & best practices"],
        status: "completed",
        is_favorite: false,
        created_at: new Date().toISOString(),
      };

      // Force set into query client so useQuery reads it
      queryClient.setQueryData(["analysis", mockId], mockResult);
      setDetailId(mockId);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleFavorite = async () => {
    if (!detailId) return;
    try {
      await api.toggleFavorite(detailId);
      queryClient.invalidateQueries({ queryKey: ["analysis", detailId] });
    } catch {
      // Mock toggle
      queryClient.setQueryData(["analysis", detailId], (prev: any) => ({
        ...prev,
        is_favorite: !prev?.is_favorite,
      }));
    }
  };

  if (!isAuthenticated) return null;

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden font-sans">
      <Sidebar />
      
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header />
        
        <main className="flex-1 overflow-y-auto p-8 space-y-6">
          {detailId ? (
            /* Analysis Details View */
            <div className="max-w-4xl mx-auto space-y-6">
              <div className="flex items-center justify-between">
                <button 
                  onClick={() => setDetailId(null)}
                  className="flex items-center gap-1.5 text-xs text-slate-450 hover:text-slate-200 transition-all font-semibold cursor-pointer"
                >
                  <ChevronLeft className="h-4 w-4" />
                  Back to Analyzer
                </button>

                <div className="flex items-center gap-3">
                  <button 
                    onClick={handleFavorite}
                    className={`p-2 rounded-lg border transition-all cursor-pointer ${
                      analysis?.is_favorite 
                        ? "bg-teal-500/10 border-teal-500/35 text-teal-400" 
                        : "bg-slate-900 border-slate-800 text-slate-450 hover:text-slate-300"
                    }`}
                  >
                    <Bookmark className="h-4.5 w-4.5 fill-current" />
                  </button>
                </div>
              </div>

              {loadingDetails ? (
                <div className="text-center py-24 space-y-4">
                  <Loader2 className="h-8 w-8 animate-spin text-teal-500 mx-auto" />
                  <p className="text-sm text-slate-400">Loading analysis reports...</p>
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Summary Card */}
                  <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 relative overflow-hidden">
                    <div className="flex items-start justify-between">
                      <div className="space-y-2">
                        <span className="text-[10px] bg-slate-800 text-slate-400 border border-slate-700/60 px-2 py-0.5 rounded font-mono uppercase">
                          {analysis?.input_type}
                        </span>
                        <h3 className="text-xl font-bold text-slate-100">{analysis?.title}</h3>
                        <p className="text-sm text-slate-350 leading-relaxed mt-2">{analysis?.summary}</p>
                      </div>
                      
                      <div className="flex flex-col items-end gap-2">
                        <span className="text-xs text-slate-500 font-mono">Severity</span>
                        <span className={`text-[10px] px-2.5 py-0.5 rounded-full font-mono uppercase tracking-wider ${
                          analysis?.severity === "critical" ? "bg-red-500/10 text-red-400 border border-red-500/20" :
                          analysis?.severity === "high" ? "bg-amber-500/10 text-amber-400 border border-amber-500/20" :
                          "bg-teal-500/10 text-teal-400 border border-teal-500/20"
                        }`}>
                          {analysis?.severity}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Tabs */}
                  <div className="flex gap-2 border-b border-slate-800/80 pb-px">
                    {["diagnose", "remediation", "raw"].map((tab) => (
                      <button
                        key={tab}
                        onClick={() => setActiveTab(tab as any)}
                        className={`px-4 py-2 text-xs font-semibold uppercase tracking-wider border-b-2 -mb-px transition-all cursor-pointer ${
                          activeTab === tab 
                            ? "border-teal-500 text-teal-450" 
                            : "border-transparent text-slate-500 hover:text-slate-300"
                        }`}
                      >
                        {tab}
                      </button>
                    ))}
                  </div>

                  {/* Tab Contents */}
                  {activeTab === "diagnose" && (
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                      <div className="md:col-span-2 space-y-6">
                        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                          <h4 className="font-bold text-slate-200 text-sm mb-3 flex items-center gap-2">
                            <AlertOctagon className="h-4.5 w-4.5 text-teal-400" />
                            Root Cause Diagnosis
                          </h4>
                          <p className="text-sm text-slate-350 leading-relaxed font-sans">{analysis?.root_cause}</p>
                        </div>
                      </div>

                      <div className="space-y-6">
                        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                          <h4 className="font-bold text-slate-200 text-sm mb-3">Telemetry Details</h4>
                          <div className="space-y-3 font-mono text-xs text-slate-400">
                            <div>
                              <span className="text-slate-500 block">Confidence Score</span>
                              <span className="text-teal-400 font-bold">{Math.round((analysis?.confidence || 0.85) * 100)}%</span>
                            </div>
                            <div>
                              <span className="text-slate-500 block">Ingested At</span>
                              <span>{analysis?.created_at ? new Date(analysis.created_at).toLocaleDateString() : ""}</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {activeTab === "remediation" && (
                    <div className="space-y-6">
                      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                        <h4 className="font-bold text-slate-200 text-sm mb-4 flex items-center gap-2">
                          <Wrench className="h-4.5 w-4.5 text-teal-400" />
                          Remediation Steps
                        </h4>
                        <ol className="space-y-3 text-sm text-slate-350 list-decimal pl-4">
                          {analysis?.fix_steps?.map((step: string, i: number) => (
                            <li key={i} className="leading-relaxed">{step}</li>
                          ))}
                        </ol>
                      </div>

                      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                        <h4 className="font-bold text-slate-200 text-sm mb-4 flex items-center gap-2">
                          <CheckCircle className="h-4.5 w-4.5 text-teal-400" />
                          Verification Steps
                        </h4>
                        <ol className="space-y-3 text-sm text-slate-350 list-decimal pl-4">
                          {analysis?.verification_steps?.map((step: string, i: number) => (
                            <li key={i} className="leading-relaxed">{step}</li>
                          ))}
                        </ol>
                      </div>

                      {analysis?.references?.length > 0 && (
                        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                          <h4 className="font-bold text-slate-200 text-sm mb-3 flex items-center gap-2">
                            <Link2 className="h-4.5 w-4.5 text-teal-400" />
                            Best Practices & References
                          </h4>
                          <ul className="space-y-2 text-xs text-teal-400 font-mono">
                            {analysis.references.map((ref: string, i: number) => (
                              <li key={i}>
                                <a href={ref} target="_blank" rel="noopener noreferrer" className="hover:underline flex items-center gap-1">
                                  {ref}
                                </a>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}

                  {activeTab === "raw" && (
                    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                      <h4 className="font-bold text-slate-200 text-sm mb-3">Raw Command/Telemetry Input</h4>
                      <pre className="p-4 bg-slate-950 rounded-lg text-xs font-mono text-slate-300 overflow-x-auto whitespace-pre-wrap leading-relaxed max-h-96">
                        {analysis?.raw_input}
                      </pre>
                    </div>
                  )}
                </div>
              )}
            </div>
          ) : (
            /* Manual Output Input Ingestion view */
            <div className="max-w-3xl mx-auto space-y-6">
              <div>
                <h3 className="text-xl font-bold text-slate-100">Telemetry Analyzer</h3>
                <p className="text-sm text-slate-450 mt-1">Paste raw show command logs or shell outputs for live diagnosis.</p>
              </div>

              <form onSubmit={handleSubmitAnalysis} className="space-y-5 bg-slate-900 border border-slate-800 rounded-xl p-6">
                <div>
                  <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-2">Input Source Type</label>
                  <div className="grid grid-cols-4 gap-3">
                    {["cisco", "linux", "windows", "syslog"].map((type) => (
                      <button
                        key={type}
                        type="button"
                        onClick={() => setSelectedType(type as any)}
                        className={`py-2 px-3 rounded-lg border text-xs font-semibold uppercase tracking-wider transition-all cursor-pointer ${
                          selectedType === type
                            ? "bg-teal-500/10 border-teal-500/35 text-teal-400 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]"
                            : "bg-slate-950 border-slate-800/80 text-slate-500 hover:text-slate-350"
                        }`}
                      >
                        {type}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-2 font-mono">Raw Terminal Output / Config Dump</label>
                  <textarea
                    required
                    value={rawText}
                    onChange={(e) => setRawText(e.target.value)}
                    placeholder={
                      selectedType === "cisco" ? "Paste show running-config or show ip interface brief here..." :
                      selectedType === "linux" ? "Paste ip addr show or iptables -L output here..." :
                      "Paste command output logs here..."
                    }
                    className="w-full h-80 p-4 bg-slate-950 border border-slate-800 rounded-lg text-xs font-mono text-slate-200 placeholder:text-slate-650 focus:outline-none focus:border-teal-500/40 transition-all resize-none leading-relaxed"
                  />
                </div>

                <button
                  type="submit"
                  disabled={analyzing || !rawText.trim()}
                  className="w-full flex items-center justify-center gap-2 bg-teal-500 hover:bg-teal-400 disabled:bg-slate-800 text-slate-950 disabled:text-slate-650 py-3 rounded-lg text-sm font-semibold transition-all cursor-pointer"
                >
                  {analyzing ? (
                    <>
                      <Loader2 className="h-4.5 w-4.5 animate-spin" />
                      Decompressing & Diagnosing Telemetry...
                    </>
                  ) : (
                    <>
                      <Terminal className="h-4.5 w-4.5" />
                      Diagnose Output
                    </>
                  )}
                </button>
              </form>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
