// 聊天核心逻辑 Hook：会话初始化、发消息、SSE 流式渲染
import { useCallback, useEffect, useRef, useState } from "react";
import { initSession, requestBackToAI, streamMessage } from "../api";
import type { AgentResult, ChatMessage } from "../types";

function now(): string {
  return new Date().toTimeString().slice(0, 5);
}

let uid = 0;
const nextId = () => Date.now() + uid++;

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isTyping, setIsTyping] = useState(false);
  const [stepText, setStepText] = useState("");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [greeted, setGreeted] = useState(false);
  const sessionRef = useRef<number | null>(null);
  // 去重 key：优先用后端消息 id，缺 id 时退回「role+内容」，保证不漏也不重
  const seenHuman = useRef<Set<string>>(new Set());
  const seenSystem = useRef<Set<string>>(new Set());

  // 拉取会话历史（含会话状态）
  const loadHistory = useCallback(async (sid: number) => {
    try {
      const res = await fetch(`/api/v1/chat/history?session_id=${sid}&limit=50`);
      const json = await res.json();
      if (json.code !== 0) return null;
      return json.data as {
        messages: Array<{ id: number; role: string; content: string; agent_type: string }>;
        session: { id: number; status: string; owner_sales_id: number | null } | null;
      } | null;
    } catch {
      return null;
    }
  }, []);

  // 初始化会话：复用旧会话则加载全量历史，新会话打招呼
  useEffect(() => {
    (async () => {
      try {
        const sid = await initSession();
        sessionRef.current = sid;
        setSessionId(sid);
        const hist = await loadHistory(sid);
        if (hist && hist.messages.length > 0) {
          const msgs: ChatMessage[] = [];
          for (const m of hist.messages) {
            const key = m.id != null ? `id:${m.id}` : `txt:${m.role}|${m.content}`;
            if (m.role === "human" && m.content) {
              seenHuman.current.add(key);
              msgs.push({ id: nextId(), role: "human", content: m.content, time: now() });
            } else if (m.role === "system" && m.content) {
              seenSystem.current.add(key);
              msgs.push({ id: nextId(), role: "system", content: m.content, time: now() });
            } else if (m.role === "assistant" && m.content) {
              msgs.push({ id: nextId(), role: "ai", content: m.content, time: now() });
            } else if (m.role === "user" && m.content) {
              msgs.push({ id: nextId(), role: "user", content: m.content, time: now() });
            }
          }
          if (msgs.length) setMessages(msgs);
        } else {
          setMessages([
            {
              id: nextId(),
              role: "ai",
              content: "您好！我是云启智能顾问，很高兴为您服务。请问您想了解哪款产品？",
              time: now(),
            },
          ]);
        }
        setGreeted(true);
      } catch (e) {
        setMessages([
          { id: nextId(), role: "system", content: "服务初始化失败，请刷新重试", time: now() },
        ]);
      }
    })();
    // 只在挂载时执行一次
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const push = useCallback((msgs: ChatMessage[]) => {
    setMessages((prev) => [...prev, ...msgs]);
  }, []);

  // 解析"转人工"标记：byAI=true →「AI 先为您服务」，false →「已转接人工」
  const resolveTransfer = useCallback((byAI: boolean) => {
    setMessages((prev) =>
      prev.map((m) =>
        m.transfer && !m.transferDone ? { ...m, transferDone: true, transferDoneByAI: byAI } : m,
      ),
    );
  }, []);

  // 轮询人工消息：销售在后台接手后回复，访客端每 4s 拉一次历史合并
  const pollHuman = useCallback(async () => {
    const sid = sessionRef.current;
    if (!sid) return;
    const data = await loadHistory(sid);
    if (!data) return;
    // 会话被销售接手（owner_sales_id 非空）→「正在转接…」变成「已转接」
    if (data.session && data.session.owner_sales_id != null) {
      resolveTransfer(false);
    }
    const fresh: ChatMessage[] = [];
    for (const m of data.messages) {
      const key = m.id != null ? `id:${m.id}` : `txt:${m.role}|${m.content}`;
      if (m.role === "human" && m.content && !seenHuman.current.has(key)) {
        seenHuman.current.add(key);
        fresh.push({ id: nextId(), role: "human", content: m.content, time: now() });
      } else if (m.role === "system" && m.content && !seenSystem.current.has(key)) {
        seenSystem.current.add(key);
        fresh.push({ id: nextId(), role: "system", content: m.content, time: now() });
      }
    }
    if (fresh.length) push(fresh);
  }, [loadHistory, push, resolveTransfer]);

  useEffect(() => {
    const t = setInterval(pollHuman, 4000);
    return () => clearInterval(t);
  }, [pollHuman]);

  const send = useCallback(
    async (text: string) => {
      const sid = sessionRef.current;
      if (!sid || !text.trim()) return;

      // 用户消息
      push([{ id: nextId(), role: "user", content: text.trim(), time: now() }]);
      setIsTyping(true);
      setStepText("正在分析客户意图…");

      try {
        await streamMessage(sid, text.trim(), {
          onStep: (content) => setStepText(content),
          onFinal: (data: AgentResult) => {
            const msgs: ChatMessage[] = [];
            // AI 文字回复：系统用 AI 服务客户 → 转人工标记解析为"AI 先为您服务"
            if (data.reply) {
              msgs.push({ id: nextId(), role: "ai", content: data.reply, time: now() });
              resolveTransfer(true);
            }
            // 报价卡
            if (data.quotation) {
              msgs.push({ id: nextId(), role: "ai", content: "", quote: data.quotation, time: now() });
            }
            // 质检提示
            if (data.compliance) {
              const c = data.compliance;
              const reason =
                c.verdict === "PASS"
                  ? "已为您确认报价，内容合规无误。"
                  : c.block_reason || `质检提示：${c.verdict}`;
              msgs.push({
                id: nextId(),
                role: "ai",
                content: "",
                qcTip: { verdict: c.verdict, reason },
                time: now(),
              });
            }
            // 转人工提示
            if (data.next_step === "transfer_human") {
              msgs.push({ id: nextId(), role: "system", content: "", transfer: true, time: now() });
            }
            // 已转人工的会话：消息直接给人工顾问，不显示 AI 回复
            if (data.routed_to_human || data.next_step === "human") {
              msgs.push({
                id: nextId(),
                role: "ai",
                content: "您的消息已发送给人工顾问，正在等待回复…",
                time: now(),
              });
            }
            if (msgs.length) push(msgs);
          },
          onError: (err) => {
            push([{ id: nextId(), role: "ai", content: `系统繁忙：${err}，请稍后再试`, time: now() }]);
          },
        });
      } finally {
        setIsTyping(false);
        setStepText("");
      }
    },
    [push, resolveTransfer],
  );

  // 访客主动放弃人工，回到 AI 顾问模式（逃生通道）
  const backToAI = useCallback(async () => {
    const sid = sessionRef.current;
    if (!sid) return;
    try {
      await requestBackToAI(sid);
      push([{ id: nextId(), role: "system", content: "已为您切换回 AI 顾问服务。", time: now() }]);
      resolveTransfer(true);
    } catch {
      /* 忽略失败，用户可再点 */
    }
  }, [push, resolveTransfer]);

  return { messages, isTyping, stepText, sessionId, greeted, send, backToAI };
}
