// 后端 API 封装 + SSE 流式解析
import type { AgentResult } from "./types";

const BASE = "/api/v1";

// 访客会话 id 持久化：刷新页面复用同一会话，对话不丢
const SESSION_KEY = "visitor_session_id";

export async function initSession(): Promise<number> {
  const existing = Number(localStorage.getItem(SESSION_KEY)) || undefined;
  const res = await fetch(`${BASE}/session/init`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: existing, // 后端校验：存在则复用，否则新建
      visitor_page: window.location.pathname,
      visitor_ua: navigator.userAgent,
    }),
  });
  const json = await res.json();
  if (json.code !== 0) throw new Error(json.message || "初始化会话失败");
  const id = json.data.session_id as number;
  localStorage.setItem(SESSION_KEY, String(id));
  return id;
}

/** 访客接受报价 */
export async function acceptQuotation(id: number): Promise<void> {
  const res = await fetch(`${BASE}/quotation/${id}/accept`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  });
  const json = await res.json();
  if (json.code !== 0) throw new Error(json.message || "接受报价失败");
}

export async function sendMessage(sessionId: number, message: string): Promise<AgentResult> {
  const res = await fetch(`${BASE}/chat/send`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  const json = await res.json();
  if (json.code !== 0) throw new Error(json.message || "发送失败");
  return json.data as AgentResult;
}

/** 访客主动放弃人工，回到 AI 顾问模式 */
export async function requestBackToAI(sessionId: number): Promise<void> {
  const res = await fetch(`${BASE}/chat/back-to-ai`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId }),
  });
  const json = await res.json();
  if (json.code !== 0) throw new Error(json.message || "操作失败");
}

/**
 * SSE 流式对话：POST + fetch ReadableStream 解析（EventSource 不支持 POST）
 * 事件格式：data: {"type":"agent_step","content":"..."} / {"type":"final","content":{...}}
 */
export async function streamMessage(
  sessionId: number,
  message: string,
  callbacks: {
    onStep: (content: string) => void;
    onFinal: (data: AgentResult) => void;
    onError: (err: string) => void;
  },
): Promise<void> {
  try {
    const res = await fetch(`${BASE}/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message }),
    });
    if (!res.ok || !res.body) {
      callbacks.onError(`请求失败 HTTP ${res.status}`);
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      // 按空行切分 SSE 事件
      const parts = buffer.split("\n\n");
      buffer = parts.pop() ?? "";
      for (const part of parts) {
        const line = part.trim();
        if (!line.startsWith("data:")) continue;
        const payload = line.slice(5).trim();
        let evt: { type: string; content: unknown };
        try {
          evt = JSON.parse(payload);
        } catch {
          continue;
        }
        if (evt.type === "agent_step") {
          callbacks.onStep(String(evt.content));
        } else if (evt.type === "final") {
          callbacks.onFinal(evt.content as AgentResult);
        } else if (evt.type === "error") {
          callbacks.onError(String(evt.content));
        }
      }
    }
  } catch (e) {
    callbacks.onError(e instanceof Error ? e.message : String(e));
  }
}
