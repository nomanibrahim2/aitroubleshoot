"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { useAuthStore } from "../../stores/auth";
import { api } from "../../lib/api";
import Sidebar from "../../components/layout/sidebar";
import Header from "../../components/layout/header";
import { ReactFlow, MiniMap, Controls, Background } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Network, Server, HardDrive, ShieldAlert, Cpu } from "lucide-react";

export default function TopologyPage() {
  const router = useRouter();
  const { isAuthenticated } = useAuthStore();
  const [selectedNode, setSelectedNode] = useState<any>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login");
    }
  }, [isAuthenticated, router]);

  const { data: topology, isLoading } = useQuery({
    queryKey: ["topology"],
    queryFn: () => api.generateTopology(),
    enabled: isAuthenticated,
  });

  if (!isAuthenticated) return null;

  // Adapt backend topology format to React Flow format with custom offsets
  const nodes = (topology?.nodes || []).map((n: any, index: number) => {
    // Basic automatic grid layout if coordinates are missing
    const col = index % 4;
    const row = Math.floor(index / 4);
    return {
      id: n.id,
      position: { x: col * 220 + 50, y: row * 180 + 50 },
      data: { 
        label: n.data?.label || n.label,
        ip: n.data?.ip || n.ip_address,
        model: n.data?.model || n.details,
        type: n.type
      },
      // Styling custom wrapper for React Flow nodes
      style: {
        background: "#0f172a",
        color: "#f8fafc",
        border: "1px solid #334155",
        borderRadius: "12px",
        padding: "14px",
        fontSize: "12px",
        width: "180px",
        boxShadow: "0 4px 12px rgba(0, 0, 0, 0.4)",
      }
    };
  });

  const edges = (topology?.edges || []).map((e: any) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    label: e.label,
    animated: !!e.animated,
    style: { stroke: "#14b8a6", strokeWidth: 1.5 }
  }));

  const handleNodeClick = (_event: any, node: any) => {
    setSelectedNode(node);
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden font-sans">
      <Sidebar />
      
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header />
        
        <div className="flex-1 flex overflow-hidden">
          {/* Main Flow Canvas */}
          <div className="flex-1 h-full relative">
            {isLoading ? (
              <div className="absolute inset-0 flex items-center justify-center bg-slate-950/80 z-10">
                <div className="text-center space-y-3">
                  <Cpu className="h-8 w-8 animate-spin text-teal-500 mx-auto" />
                  <p className="text-sm text-slate-400">Rendering topology maps...</p>
                </div>
              </div>
            ) : null}

            <ReactFlow
              nodes={nodes}
              edges={edges}
              onNodeClick={handleNodeClick}
              fitView
              className="bg-slate-950"
            >
              <Controls className="bg-slate-900 border border-slate-800 text-slate-100" />
              <Background color="#334155" gap={24} size={1} />
            </ReactFlow>
          </div>

          {/* Details Sidebar Panel */}
          {selectedNode && (
            <div className="w-80 bg-slate-900 border-l border-slate-800 flex flex-col p-6 overflow-y-auto shrink-0 select-none">
              <div className="flex items-center justify-between pb-4 border-b border-slate-850">
                <h4 className="font-bold text-slate-200 text-sm flex items-center gap-2">
                  <Server className="h-4.5 w-4.5 text-teal-400" />
                  Node Details
                </h4>
                <button 
                  onClick={() => setSelectedNode(null)}
                  className="text-xs text-slate-500 hover:text-slate-350 cursor-pointer"
                >
                  Close
                </button>
              </div>

              <div className="mt-5 space-y-4 text-xs font-mono">
                <div>
                  <span className="text-slate-500 block">Hostname</span>
                  <span className="text-slate-200 text-sm font-semibold">{selectedNode.data.label}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Device Role</span>
                  <span className="text-teal-450 uppercase">{selectedNode.data.type}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Management IP</span>
                  <span className="text-slate-300">{selectedNode.data.ip || "unassigned"}</span>
                </div>
                {selectedNode.data.model && (
                  <div>
                    <span className="text-slate-500 block">Hardware / OS</span>
                    <span className="text-slate-300">{selectedNode.data.model}</span>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
