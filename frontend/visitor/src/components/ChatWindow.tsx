import { useEffect, useRef, useState } from "react";
import type { ChatMessage } from "../types";
import ChatBubble from "./ChatBubble";
import QuickReplies from "./QuickReplies";
import TypingIndicator from "./TypingIndicator";

interface Props {
  messages: ChatMessage[];
  isTyping: boolean;
  stepText: string;
  onSend: (text: string) => void;
  onClose: () => void;
  onBackToAI: () => void;
}

export default function ChatWindow({ messages, isTyping, stepText, onSend, onClose, onBackToAI }: Props) {
  // 处于"转人工"状态（等待中或已接人工）且未回 AI → 显示"返回 AI"逃生按钮
  const showBackToAI = messages.some((m) => m.transfer && !m.transferDoneByAI);
  const [input, setInput] = useState("");
  const listRef = useRef<HTMLDivElement>(null);

  // 新消息自动滚到底部
  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, isTyping]);

  const submit = () => {
    if (!input.trim()) return;
    onSend(input);
    setInput("");
  };

  return (
    <div className="chat">
      <div className="chat-head">
        <div className="ai-avatar">✨</div>
        <div>
          <div className="head-title">云启智能顾问</div>
          <div className="head-sub">
            <span className="status-dot" />
            在线 · 秒回
          </div>
        </div>
        <div className="head-icons">
          <button className="head-btn" onClick={onClose} aria-label="收起">–</button>
        </div>
      </div>

      <div className="chat-body" ref={listRef}>
        <div className="date-div">
          <span>今天</span>
        </div>
        {messages.map((m) => (
          <ChatBubble key={m.id} msg={m} />
        ))}
        {isTyping && <TypingIndicator stepText={stepText} />}
      </div>

      {showBackToAI && (
        <div style={{ textAlign: "center", padding: "4px 0" }}>
          <button className="back-ai" onClick={onBackToAI}>不再需要人工，返回 AI 顾问</button>
        </div>
      )}

      <QuickReplies onSend={onSend} />
      <div className="chat-foot">
        <input
          className="inp-round"
          placeholder="输入消息咨询…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && submit()}
        />
        <button className="send" onClick={submit} aria-label="发送">➤</button>
      </div>
    </div>
  );
}
