"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { Activity, Bell, Heart, ShieldAlert } from "lucide-react";

export default function Header() {
  const { data: health } = useQuery({
    queryKey: ["system-health"],
    queryFn: () => api.getSystemHealth(),
    refetchInterval: 30000,
  });

  return (
    <header className="h-16 bg-slate-900 border-b border-slate-800 px-8 flex items-center justify-between">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-slate-950 border border-slate-800 text-xs font-medium text-slate-400 select-none">
          <Activity className="h-3.5 w-3.5 text-teal-400 animate-pulse" />
          <span>System Status:</span>
          <span className="text-teal-400 font-semibold uppercase">{health?.status || "operational"}</span>
        </div>
      </div>

      <div className="flex items-center gap-4">
        <button className="relative p-2 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-all cursor-pointer">
          <Bell className="h-5 w-5" />
          <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-teal-500 animate-ping"></span>
        </button>

        <div className="h-8 w-[1px] bg-slate-800"></div>

        <div className="flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-teal-500"></div>
          <span className="text-xs font-semibold text-slate-400 font-mono">NODE-US-EAST</span>
        </div>
      </div>
    </header>
  );
}
