"use client";

import Link from "next/link";
import { 
  Terminal, 
  ShieldCheck, 
  Cpu, 
  Network, 
  GitCompare, 
  ArrowRight,
  Database,
  Search,
  BookOpen
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans relative overflow-hidden">
      {/* Decorative gradient overlay */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full max-w-7xl h-96 bg-[radial-gradient(circle_at_top,_rgba(20,184,166,0.15),_transparent_70%)] -z-10"></div>

      {/* Header / Navbar */}
      <header className="max-w-7xl w-full mx-auto px-6 h-20 flex items-center justify-between">
        <div className="flex items-center gap-3 select-none">
          <div className="h-9 w-9 rounded-lg bg-teal-500 flex items-center justify-center text-slate-950 font-bold text-xl shadow-[0_0_15px_rgba(20,184,166,0.4)]">
            N
          </div>
          <div>
            <h1 className="font-bold text-slate-100 leading-tight">NetMind AI</h1>
            <p className="text-[10px] text-teal-400 font-mono tracking-wider uppercase">Troubleshooting Suite</p>
          </div>
        </div>

        <Link
          href="/auth/login"
          className="flex items-center gap-1.5 bg-slate-900 hover:bg-slate-850 border border-slate-800 hover:border-slate-700 text-slate-200 px-4.5 py-2 rounded-lg text-xs font-bold transition-all shadow-sm cursor-pointer"
        >
          Sign In
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </header>

      {/* Hero Section */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 flex flex-col items-center justify-center text-center py-20 space-y-8">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-500/10 border border-teal-500/20 text-xs font-semibold text-teal-450 tracking-wide uppercase select-none">
          <Cpu className="h-3.5 w-3.5" />
          CCNP/CCIE Autonomous Engine
        </div>

        <h2 className="text-4xl md:text-6xl font-extrabold text-slate-100 max-w-3xl leading-[1.1] tracking-tight">
          AI-Powered network diagnosis built for <span className="text-transparent bg-clip-text bg-gradient-to-r from-teal-400 to-emerald-450">Scale</span>
        </h2>

        <p className="text-base md:text-lg text-slate-400 max-w-xl leading-relaxed">
          Ingest raw Cisco configs, Linux outputs, packet captures, or log files. Diagnose issues, receive step-by-step remediation plans, and compare network states.
        </p>

        <div className="flex flex-col sm:flex-row items-center gap-4">
          <Link
            href="/auth/login"
            className="flex items-center gap-2 bg-teal-500 hover:bg-teal-400 text-slate-950 px-7 py-3.5 rounded-xl text-sm font-bold transition-all shadow-[0_0_20px_rgba(20,184,166,0.35)] hover:shadow-[0_0_30px_rgba(20,184,166,0.55)] cursor-pointer"
          >
            Launch Diagnostics Studio
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {/* Feature Grid */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-6 w-full pt-20">
          <div className="bg-slate-900/60 border border-slate-800/80 rounded-2xl p-6 text-left space-y-3.5 hover:border-slate-850 hover:bg-slate-900 transition-all select-none">
            <div className="h-10 w-10 bg-teal-500/10 rounded-xl flex items-center justify-center text-teal-450 border border-teal-500/20">
              <Terminal className="h-5 w-5" />
            </div>
            <h3 className="text-base font-bold text-slate-200">CLI Ingest Analyzer</h3>
            <p className="text-xs text-slate-450 leading-relaxed">
              Parse show ip interface brief, show ip route, show vlan brief, show spanning-tree, ipconfig, and route print with regex validation engines.
            </p>
          </div>

          <div className="bg-slate-900/60 border border-slate-800/80 rounded-2xl p-6 text-left space-y-3.5 hover:border-slate-850 hover:bg-slate-900 transition-all select-none">
            <div className="h-10 w-10 bg-teal-500/10 rounded-xl flex items-center justify-center text-teal-450 border border-teal-500/20">
              <GitCompare className="h-5 w-5" />
            </div>
            <h3 className="text-base font-bold text-slate-200">Semantic Config Diff</h3>
            <p className="text-xs text-slate-450 leading-relaxed">
              Compare configs before and after. Automatically extract changed Access Lists, VLAN rules, static routes, and NAT translations.
            </p>
          </div>

          <div className="bg-slate-900/60 border border-slate-800/80 rounded-2xl p-6 text-left space-y-3.5 hover:border-slate-850 hover:bg-slate-900 transition-all select-none">
            <div className="h-10 w-10 bg-teal-500/10 rounded-xl flex items-center justify-center text-teal-450 border border-teal-500/20">
              <Network className="h-5 w-5" />
            </div>
            <h3 className="text-base font-bold text-slate-200">Interactive Topologies</h3>
            <p className="text-xs text-slate-450 leading-relaxed">
              Generate zoomable React Flow topology graphs showing routing adjacencies, VLAN configurations, subnets, and connected servers.
            </p>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-8 bg-slate-950/80 text-center select-none shrink-0">
        <p className="text-[11px] text-slate-550 font-mono">
          &copy; 2026 NetMind AI. Built under Cisco & OpenAI Best Practice Guidelines.
        </p>
      </footer>
    </div>
  );
}
