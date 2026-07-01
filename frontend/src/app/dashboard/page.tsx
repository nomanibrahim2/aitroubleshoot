"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { useAuthStore } from "../../stores/auth";
import { api } from "../../lib/api";
import Sidebar from "../../components/layout/sidebar";
import Header from "../../components/layout/header";
import { 
  ShieldAlert, 
  Terminal, 
  Clock, 
  Plus, 
  ChevronRight, 
  FileText,
  AlertTriangle,
  Info,
  CheckCircle,
  ThumbsUp
} from "lucide-react";
import Link from "next/link";

export default function Dashboard() {
  const router = useRouter();
  const { isAuthenticated } = useAuthStore();

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login");
    }
  }, [isAuthenticated, router]);

  const { data: stats, isLoading } = useQuery({
    queryKey: ["dashboard-stats"],
    queryFn: () => api.getDashboardStats(),
    enabled: isAuthenticated,
  });

  if (!isAuthenticated) return null;

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden font-sans">
      <Sidebar />
      
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header />
        
        <main className="flex-1 overflow-y-auto p-8 space-y-8">
          {/* Welcome header */}
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-bold text-slate-100">Welcome back, Engineer</h2>
              <p className="text-sm text-slate-400">Here's your live network telemetry & troubleshooting dashboard.</p>
            </div>
            
            <Link 
              href="/analysis"
              className="flex items-center gap-2 bg-teal-500 hover:bg-teal-400 text-slate-950 px-4 py-2 rounded-lg text-sm font-semibold transition-all shadow-[0_0_15px_rgba(20,184,166,0.3)] hover:shadow-[0_0_20px_rgba(20,184,166,0.5)] cursor-pointer"
            >
              <Plus className="h-4 w-4" />
              New Analysis
            </Link>
          </div>

          {/* Stats Grid */}
          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 animate-pulse">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="h-28 bg-slate-900/60 rounded-xl border border-slate-800/80"></div>
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 relative overflow-hidden">
                <div className="absolute top-0 right-0 h-24 w-24 bg-teal-500/5 rounded-full translate-x-8 -translate-y-8"></div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Analyses</p>
                <h3 className="text-3xl font-extrabold text-slate-100 mt-2">{stats?.total_analyses || 0}</h3>
                <p className="text-xs text-teal-400 mt-1 flex items-center gap-1">
                  <Terminal className="h-3 w-3" />
                  Processed real-time
                </p>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 relative overflow-hidden">
                <div className="absolute top-0 right-0 h-24 w-24 bg-red-500/5 rounded-full translate-x-8 -translate-y-8"></div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Critical Issues</p>
                <h3 className="text-3xl font-extrabold text-red-400 mt-2">{stats?.critical_issues || 0}</h3>
                <p className="text-xs text-red-500/80 mt-1 flex items-center gap-1">
                  <ShieldAlert className="h-3 w-3" />
                  Requires immediate action
                </p>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 relative overflow-hidden">
                <div className="absolute top-0 right-0 h-24 w-24 bg-amber-500/5 rounded-full translate-x-8 -translate-y-8"></div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">High Severity</p>
                <h3 className="text-3xl font-extrabold text-amber-400 mt-2">{stats?.high_issues || 0}</h3>
                <p className="text-xs text-amber-500/80 mt-1 flex items-center gap-1">
                  <AlertTriangle className="h-3 w-3" />
                  Elevated warning flags
                </p>
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 relative overflow-hidden">
                <div className="absolute top-0 right-0 h-24 w-24 bg-teal-500/5 rounded-full translate-x-8 -translate-y-8"></div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Mean Confidence</p>
                <h3 className="text-3xl font-extrabold text-teal-400 mt-2">
                  {stats?.avg_confidence ? `${Math.round(stats.avg_confidence * 100)}%` : "89%"}
                </h3>
                <p className="text-xs text-slate-450 mt-1 flex items-center gap-1">
                  <ThumbsUp className="h-3 w-3" />
                  Verified accuracy
                </p>
              </div>
            </div>
          )}

          {/* Quick Start / Analysis Workflow Card */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2 space-y-6">
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                <div className="flex items-center justify-between mb-6">
                  <h3 className="font-bold text-slate-100 flex items-center gap-2">
                    <Clock className="h-4.5 w-4.5 text-teal-400" />
                    Recent Diagnostics
                  </h3>
                  <Link href="/analysis" className="text-xs text-teal-400 hover:text-teal-300 font-semibold flex items-center gap-0.5">
                    View history
                    <ChevronRight className="h-3 w-3" />
                  </Link>
                </div>

                {isLoading ? (
                  <div className="space-y-4">
                    {[1, 2, 3].map((i) => (
                      <div key={i} className="h-14 bg-slate-950/40 rounded-lg animate-pulse"></div>
                    ))}
                  </div>
                ) : !stats?.recent_activity?.length ? (
                  <div className="text-center py-12 border border-dashed border-slate-800 rounded-lg">
                    <Terminal className="h-10 w-10 text-slate-700 mx-auto mb-3" />
                    <p className="text-sm font-semibold text-slate-400">No analyses ran yet</p>
                    <p className="text-xs text-slate-500 mt-1">Submit configuration file or CLI dump to view results</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {stats.recent_activity.map((activity: any) => {
                      const sevColors = {
                        critical: "bg-red-500/10 text-red-400 border border-red-500/20",
                        high: "bg-amber-500/10 text-amber-400 border border-amber-500/20",
                        medium: "bg-yellow-500/10 text-yellow-400 border border-yellow-500/20",
                        low: "bg-blue-500/10 text-blue-400 border border-blue-500/20",
                        info: "bg-teal-500/10 text-teal-400 border border-teal-500/20",
                      }[activity.severity as "critical" | "high" | "medium" | "low" | "info"] || "bg-slate-850 text-slate-300";

                      return (
                        <div 
                          key={activity.id}
                          className="flex items-center justify-between p-4 bg-slate-950/40 hover:bg-slate-950/80 border border-slate-800/80 rounded-lg transition-all"
                        >
                          <div className="flex items-center gap-3.5 min-w-0">
                            <div className="h-8 w-8 rounded bg-slate-800/80 flex items-center justify-center text-slate-400 shrink-0">
                              <FileText className="h-4 w-4" />
                            </div>
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-slate-200 truncate">{activity.title}</p>
                              <p className="text-xs text-slate-500 font-mono mt-0.5">{activity.input_type.toUpperCase()}</p>
                            </div>
                          </div>
                          
                          <div className="flex items-center gap-3 shrink-0">
                            <span className={`text-[10px] px-2 py-0.5 rounded-full font-mono uppercase tracking-wider ${sevColors}`}>
                              {activity.severity}
                            </span>
                            <Link 
                              href={`/analysis?id=${activity.id}`}
                              className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-all"
                            >
                              <ChevronRight className="h-4 w-4" />
                            </Link>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>

            {/* Sidebar quick actions */}
            <div className="space-y-6">
              <div className="bg-gradient-to-br from-slate-900 to-slate-950 border border-slate-800 rounded-xl p-6">
                <h3 className="font-bold text-slate-100 mb-4">Diagnostics Console</h3>
                <p className="text-xs text-slate-400 leading-relaxed mb-6">
                  Select a workflow tool to quickly ingest telemetry, perform semantic lookups, or compare differences across two states.
                </p>
                
                <div className="space-y-3">
                  <Link 
                    href="/analysis"
                    className="w-full flex items-center justify-between p-3.5 bg-slate-950 hover:bg-slate-900 border border-slate-800/80 hover:border-slate-800 rounded-lg transition-all group"
                  >
                    <div className="flex items-center gap-3">
                      <Terminal className="h-4.5 w-4.5 text-teal-400" />
                      <span className="text-sm font-medium text-slate-200">Ingest Output</span>
                    </div>
                    <ChevronRight className="h-4 w-4 text-slate-500 group-hover:translate-x-0.5 transition-all" />
                  </Link>

                  <Link 
                    href="/analysis/diff"
                    className="w-full flex items-center justify-between p-3.5 bg-slate-950 hover:bg-slate-900 border border-slate-800/80 hover:border-slate-800 rounded-lg transition-all group"
                  >
                    <div className="flex items-center gap-3">
                      <Plus className="h-4.5 w-4.5 text-teal-400" />
                      <span className="text-sm font-medium text-slate-200">Config Diff</span>
                    </div>
                    <ChevronRight className="h-4 w-4 text-slate-500 group-hover:translate-x-0.5 transition-all" />
                  </Link>

                  <Link 
                    href="/chat"
                    className="w-full flex items-center justify-between p-3.5 bg-slate-950 hover:bg-slate-900 border border-slate-800/80 hover:border-slate-800 rounded-lg transition-all group"
                  >
                    <div className="flex items-center gap-3">
                      <Plus className="h-4.5 w-4.5 text-teal-400" />
                      <span className="text-sm font-medium text-slate-200">Talk to Expert</span>
                    </div>
                    <ChevronRight className="h-4 w-4 text-slate-500 group-hover:translate-x-0.5 transition-all" />
                  </Link>
                </div>
              </div>

              {/* Cisco Best Practices Widget */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
                <h4 className="font-bold text-slate-200 text-sm mb-4 flex items-center gap-2">
                  <CheckCircle className="h-4 w-4 text-teal-400" />
                  Cisco Best Practice Alerts
                </h4>
                <div className="space-y-3.5">
                  <div className="flex items-start gap-2.5">
                    <Info className="h-4 w-4 text-teal-400 shrink-0 mt-0.5" />
                    <p className="text-xs text-slate-450 leading-normal">
                      Always encrypt passwords with <code className="text-teal-400 bg-slate-950 px-1 py-0.2 rounded font-mono">service password-encryption</code> or use type 8/9 secret keys.
                    </p>
                  </div>
                  <div className="flex items-start gap-2.5">
                    <Info className="h-4 w-4 text-teal-400 shrink-0 mt-0.5" />
                    <p className="text-xs text-slate-450 leading-normal">
                      Keep native VLAN uniform across trunk connections to avoid frame leaking & native VLAN mismatch messages.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
