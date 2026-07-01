"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuthStore } from "../../stores/auth";
import { 
  LayoutDashboard, 
  MessageSquare, 
  FileText, 
  Network, 
  GitCompare, 
  Settings, 
  LogOut,
  Terminal,
  Activity
} from "lucide-react";

export default function Sidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const { clearAuth, user } = useAuthStore();

  const menuItems = [
    { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
    { name: "AI Chat", href: "/chat", icon: MessageSquare },
    { name: "Command Analysis", href: "/analysis", icon: Terminal },
    { name: "Config Comparison", href: "/analysis/diff", icon: GitCompare },
    { name: "Topology Viewer", href: "/topology", icon: Network },
    { name: "Settings", href: "/settings", icon: Settings },
  ];

  const handleLogout = () => {
    clearAuth();
    router.push("/");
  };

  return (
    <aside className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col h-full select-none text-slate-300">
      <div className="p-6 border-b border-slate-800 flex items-center gap-3">
        <div className="h-9 w-9 rounded-lg bg-teal-500 flex items-center justify-center text-slate-950 font-bold text-xl shadow-[0_0_15px_rgba(20,184,166,0.4)]">
          N
        </div>
        <div>
          <h1 className="font-bold text-slate-100 leading-tight">NetMind AI</h1>
          <p className="text-[10px] text-teal-400 font-mono tracking-wider uppercase">SaaS Suite</p>
        </div>
      </div>

      <nav className="flex-1 px-4 py-6 space-y-1.5 overflow-y-auto">
        {menuItems.map((item) => {
          const isActive = pathname.startsWith(item.href);
          return (
            <Link
              key={item.name}
              href={item.href}
              className={`flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                isActive 
                  ? "bg-teal-500/10 text-teal-400 border border-teal-500/20 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]" 
                  : "hover:bg-slate-800/60 hover:text-slate-100 border border-transparent"
              }`}
            >
              <item.icon className={`h-4.5 w-4.5 ${isActive ? "text-teal-400" : "text-slate-400 group-hover:text-slate-200"}`} />
              {item.name}
            </Link>
          );
        })}
      </nav>

      {user && (
        <div className="p-4 border-t border-slate-800 bg-slate-950/40">
          <div className="flex items-center gap-3 px-2 py-1.5">
            <div className="h-9 w-9 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center font-semibold text-slate-200">
              {user.full_name ? user.full_name[0].toUpperCase() : "U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-slate-200 truncate">{user.full_name || "User"}</p>
              <p className="text-xs text-slate-400 truncate">{user.email}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full mt-3 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-semibold bg-slate-800/80 hover:bg-red-500/10 hover:text-red-400 text-slate-400 border border-slate-700/60 hover:border-red-500/20 transition-all cursor-pointer"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      )}
    </aside>
  );
}
