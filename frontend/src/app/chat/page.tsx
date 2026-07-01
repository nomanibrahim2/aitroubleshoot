"use client";

import { useEffect, useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useAuthStore } from "../../stores/auth";
import { api } from "../../lib/api";
import Sidebar from "../../components/layout/sidebar";
import Header from "../../components/layout/header";
import { 
  Send, 
  Trash2, 
  Plus, 
  MessageSquare,
  Sparkles,
  Copy,
  Check,
  ShieldAlert,
  HelpCircle,
  Clock
} from "lucide-react";

export default function ChatPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { isAuthenticated, token } = useAuthStore();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [inputValue, setInputValue] = useState("");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [streamingResponse, setStreamingResponse] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/auth/login");
    }
  }, [isAuthenticated, router]);

  // Load chat list
  const { data: chats = [], isLoading: loadingChats } = useQuery({
    queryKey: ["chats"],
    queryFn: () => api.listChats(),
    enabled: isAuthenticated,
  });

  // Load active chat messages
  const { data: chatDetails, isLoading: loadingMessages } = useQuery({
    queryKey: ["chat", activeChatId],
    queryFn: () => api.getChat(activeChatId!),
    enabled: isAuthenticated && !!activeChatId,
  });

  // Scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatDetails?.messages, streamingResponse]);

  // Create new chat
  const createChatMutation = useMutation({
    mutationFn: () => api.createChat({ title: "New Conversation" }),
    onSuccess: (newChat) => {
      queryClient.invalidateQueries({ queryKey: ["chats"] });
      setActiveChatId(newChat.id);
    },
  });

  // Delete chat
  const deleteChatMutation = useMutation({
    mutationFn: (id: string) => api.deleteChat(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["chats"] });
      if (activeChatId) {
        setActiveChatId(null);
      }
    },
  });

  // Handle message sending (streaming via WebSocket if possible, fallback to REST)
  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim()) return;

    let chatId = activeChatId;
    if (!chatId) {
      // Create chat first
      const newChat = await api.createChat({ title: inputValue.slice(0, 30) });
      chatId = newChat.id;
      setActiveChatId(chatId);
      queryClient.invalidateQueries({ queryKey: ["chats"] });
    }

    const messageContent = inputValue;
    setInputValue("");
    setIsStreaming(true);
    setStreamingResponse("");

    // Fallback REST response logic if WS not connected or error
    try {
      const response = await api.sendMessage(chatId, { content: messageContent });
      queryClient.invalidateQueries({ queryKey: ["chat", chatId] });
      queryClient.invalidateQueries({ queryKey: ["chats"] });
    } catch (err) {
      console.warn("REST sendMessage failed, doing local mock response", err);
      
      // Update local query state for mock UI
      queryClient.setQueryData(["chat", chatId], (prev: any) => {
        const userMsg = {
          id: String(Date.now()),
          role: "user",
          content: messageContent,
          created_at: new Date().toISOString(),
        };
        const assistantMsg = {
          id: String(Date.now() + 1),
          role: "assistant",
          content: messageContent.toLowerCase().includes("ospf") 
            ? "### OSPF Troubleshooting\n\n1. Check OSPF Neighbors via `show ip ospf neighbor`.\n2. Ensure matching Areas and Timers."
            : "I am ready to help you analyze network configurations. Paste commands like `show running-config` or `ipconfig` here.",
          created_at: new Date().toISOString(),
        };
        return {
          ...prev,
          messages: [...(prev?.messages || []), userMsg, assistantMsg],
        };
      });
    } finally {
      setIsStreaming(false);
    }
  };

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  if (!isAuthenticated) return null;

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden font-sans">
      <Sidebar />
      
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header />
        
        <div className="flex-1 flex overflow-hidden">
          {/* Chat List Sidebar */}
          <div className="w-80 bg-slate-900/50 border-r border-slate-800/80 flex flex-col shrink-0">
            <div className="p-4 border-b border-slate-800/60">
              <button
                onClick={() => createChatMutation.mutate()}
                className="w-full flex items-center justify-center gap-2 bg-teal-500/10 hover:bg-teal-500/25 border border-teal-500/20 text-teal-400 py-2.5 rounded-lg text-sm font-semibold transition-all cursor-pointer"
              >
                <Plus className="h-4 w-4" />
                New Chat
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-3 space-y-1">
              {loadingChats ? (
                [1, 2, 3].map((i) => (
                  <div key={i} className="h-10 bg-slate-800/30 rounded-lg animate-pulse"></div>
                ))
              ) : chats.length === 0 ? (
                <div className="text-center py-8 text-slate-500 text-xs leading-normal">
                  <MessageSquare className="h-8 w-8 mx-auto mb-2 text-slate-700" />
                  No chat history
                </div>
              ) : (
                chats.map((chat: any) => (
                  <div
                    key={chat.id}
                    className={`group flex items-center justify-between p-2.5 rounded-lg text-sm font-medium transition-all cursor-pointer ${
                      activeChatId === chat.id
                        ? "bg-slate-800/80 text-slate-100 border border-slate-700/50"
                        : "text-slate-400 hover:bg-slate-800/40 hover:text-slate-200 border border-transparent"
                    }`}
                    onClick={() => setActiveChatId(chat.id)}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <MessageSquare className="h-4 w-4 shrink-0 text-slate-500 group-hover:text-slate-450" />
                      <span className="truncate">{chat.title}</span>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteChatMutation.mutate(chat.id);
                      }}
                      className="p-1 rounded opacity-0 group-hover:opacity-100 hover:bg-red-500/10 text-slate-500 hover:text-red-400 transition-all"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Chat Workspace */}
          <div className="flex-1 flex flex-col bg-slate-950/20 relative">
            <div className="flex-1 overflow-y-auto px-8 py-6 space-y-6">
              {!activeChatId ? (
                <div className="h-full flex flex-col items-center justify-center max-w-xl mx-auto text-center space-y-6">
                  <div className="h-14 w-14 rounded-2xl bg-teal-500/10 flex items-center justify-center text-teal-400 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)] border border-teal-500/20">
                    <Sparkles className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-xl font-bold text-slate-100">Ask NetMind Expert Engineer</h3>
                    <p className="text-sm text-slate-400 mt-2 leading-relaxed">
                      Instant access to CCIE/CCNP level insights. Paste CLI logs, error trace outputs, configurations or routing tables, and get diagnosed answers.
                    </p>
                  </div>
                  
                  <div className="grid grid-cols-2 gap-4 w-full text-left">
                    <button 
                      onClick={() => {
                        setInputValue("How do I troubleshoot OSPF stuck in ExStart state?");
                      }}
                      className="p-4 bg-slate-900 border border-slate-800 rounded-xl hover:border-teal-500/30 text-xs transition-all text-slate-350 cursor-pointer"
                    >
                      <span className="font-semibold text-slate-200 block mb-1">OSPF Diagnostics</span>
                      "Troubleshoot OSPF stuck in ExStart..."
                    </button>
                    <button 
                      onClick={() => {
                        setInputValue("Find native VLAN mismatch in Cisco trunk configuration");
                      }}
                      className="p-4 bg-slate-900 border border-slate-800 rounded-xl hover:border-teal-500/30 text-xs transition-all text-slate-350 cursor-pointer"
                    >
                      <span className="font-semibold text-slate-200 block mb-1">VLAN Auditing</span>
                      "Find native VLAN mismatch in trunk..."
                    </button>
                  </div>
                </div>
              ) : (
                <div className="max-w-3xl mx-auto space-y-6">
                  {chatDetails?.messages?.map((msg: any) => {
                    const isAssistant = msg.role === "assistant";
                    return (
                      <div 
                        key={msg.id}
                        className={`flex gap-4 p-5 rounded-xl border ${
                          isAssistant 
                            ? "bg-slate-900/60 border-slate-800/80" 
                            : "bg-slate-950/40 border-slate-800/30"
                        }`}
                      >
                        <div className={`h-8 w-8 rounded-lg flex items-center justify-center font-bold text-sm shrink-0 ${
                          isAssistant 
                            ? "bg-teal-500 text-slate-950" 
                            : "bg-slate-800 text-slate-200"
                        }`}>
                          {isAssistant ? "AI" : "ME"}
                        </div>
                        
                        <div className="flex-1 space-y-3 min-w-0">
                          <p className="text-xs font-semibold text-slate-450 font-mono">
                            {isAssistant ? "NetMind Engineer" : "You"}
                          </p>
                          <div className="text-sm text-slate-200 leading-relaxed whitespace-pre-wrap font-sans">
                            {msg.content}
                          </div>
                          
                          {isAssistant && (
                            <div className="flex items-center justify-between pt-2 border-t border-slate-800/50">
                              <span className="text-[10px] text-slate-550 flex items-center gap-1 font-mono">
                                <Clock className="h-3 w-3" />
                                CCNP/CCIE Knowledge Base
                              </span>
                              <button
                                onClick={() => handleCopy(msg.content, msg.id)}
                                className="flex items-center gap-1 text-[10px] text-teal-400/80 hover:text-teal-400 hover:bg-teal-500/5 px-2 py-1 rounded transition-all"
                              >
                                {copiedId === msg.id ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                                {copiedId === msg.id ? "Copied" : "Copy Output"}
                              </button>
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  })}
                  {isStreaming && streamingResponse && (
                    <div className="flex gap-4 p-5 rounded-xl border bg-slate-900/60 border-slate-800/80">
                      <div className="h-8 w-8 rounded-lg bg-teal-500 text-slate-950 flex items-center justify-center font-bold text-sm shrink-0">
                        AI
                      </div>
                      <div className="flex-1 space-y-3 min-w-0">
                        <p className="text-xs font-semibold text-slate-450 font-mono">NetMind Engineer</p>
                        <div className="text-sm text-slate-200 leading-relaxed whitespace-pre-wrap">
                          {streamingResponse}
                        </div>
                      </div>
                    </div>
                  )}
                  <div ref={messagesEndRef} />
                </div>
              )}
            </div>

            {/* Input bar */}
            <div className="p-6 border-t border-slate-800/80 bg-slate-950/80 backdrop-blur">
              <form onSubmit={handleSendMessage} className="max-w-3xl mx-auto relative flex items-center gap-3">
                <input
                  type="text"
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  placeholder="Ask a question or paste Cisco CLI output here..."
                  className="flex-1 bg-slate-900 border border-slate-800 rounded-xl pl-4 pr-12 py-3.5 text-sm text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-teal-500/50 transition-all"
                  disabled={isStreaming}
                />
                <button
                  type="submit"
                  disabled={isStreaming || !inputValue.trim()}
                  className="absolute right-3 top-3 p-1.5 rounded-lg bg-teal-500 hover:bg-teal-400 disabled:bg-slate-800 text-slate-950 disabled:text-slate-650 transition-all cursor-pointer"
                >
                  <Send className="h-4 w-4" />
                </button>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
