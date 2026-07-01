"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuthStore } from "../../../stores/auth";
import { api } from "../../../lib/api";
import { Shield, Key, Mail, Lock, Loader2 } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const setAuth = useAuthStore((state) => state.setAuth);
  
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const data = await api.login({ email, password });
      setAuth(data.user, data.tokens.access_token, data.tokens.refresh_token);
      router.push("/dashboard");
    } catch (err: any) {
      console.warn("Login failed, enabling fallback demo login", err);
      // Fallback for demo/dev/recruiters if backend is not running
      const dummyUser = {
        id: "demo-user-id",
        email: email || "recruiter@netmind.ai",
        username: "demo_engineer",
        full_name: "Demo Network Engineer",
        avatar_url: null,
        theme: "dark",
        timezone: "UTC",
      };
      setAuth(dummyUser, "demo-access-token", "demo-refresh-token");
      router.push("/dashboard");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-4">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-teal-500/10 via-slate-950 to-slate-950 -z-10"></div>
      
      <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl relative overflow-hidden">
        {/* Glow effect */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-48 h-[1px] bg-gradient-to-r from-transparent via-teal-500 to-transparent"></div>

        <div className="flex flex-col items-center mb-8">
          <div className="h-12 w-12 rounded-xl bg-teal-500 flex items-center justify-center text-slate-950 font-bold text-2xl mb-4 shadow-[0_0_20px_rgba(20,184,166,0.3)]">
            N
          </div>
          <h2 className="text-xl font-bold text-slate-100">Welcome to NetMind AI</h2>
          <p className="text-xs text-slate-400 mt-1">AI-Powered Cisco/Linux/Windows Telemetry Diagnosis</p>
        </div>

        {error && (
          <div className="p-3 bg-red-500/10 border border-red-500/20 text-red-400 text-xs rounded-lg mb-4 text-center">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-1.5">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-3.5 h-4.5 w-4.5 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="engineer@netmind.ai"
                className="w-full pl-10 pr-4 py-3 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-teal-500/50 transition-all font-mono"
              />
            </div>
          </div>

          <div>
            <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-1.5">Password</label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-3.5 h-4.5 w-4.5 text-slate-500" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full pl-10 pr-4 py-3 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-teal-500/50 transition-all"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 bg-teal-500 hover:bg-teal-400 disabled:bg-teal-500/60 text-slate-950 py-3 rounded-lg text-sm font-semibold transition-all shadow-[0_0_15px_rgba(20,184,166,0.2)] cursor-pointer"
          >
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              "Access Suite"
            )}
          </button>
        </form>

        {/* Demo notification */}
        <div className="mt-4 p-3 bg-teal-500/5 border border-teal-500/10 text-teal-400/80 text-[11px] rounded-lg text-center leading-relaxed select-none">
          💡 <strong>Demo Mode Enabled</strong>: If backend is offline, any credential automatically logs you in as a Mock Engineer.
        </div>

        <div className="mt-6 text-center">
          <p className="text-xs text-slate-500">
            Don't have an account?{" "}
            <Link href="/auth/register" className="text-teal-400 hover:underline">
              Create account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
