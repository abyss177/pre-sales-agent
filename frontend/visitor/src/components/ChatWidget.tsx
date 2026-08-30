import { useEffect, useState } from "react";
import { useChat } from "../hooks/useChat";
import { registerChat } from "../chatBus";
import ChatWindow from "./ChatWindow";

// 浮窗触发器 + 聊天窗口
export default function ChatWidget() {
  const [open, setOpen] = useState(true);
  const chat = useChat();

  // 注册给官网按钮：打开聊天窗 + 发送预设消息
  useEffect(() => {
    registerChat((text) => {
      setOpen(true);
      if (text) chat.send(text);
    });
  }, [chat.send]);

  return (
    <div className="chat-wrap">
      {open && (
        <ChatWindow
          messages={chat.messages}
          isTyping={chat.isTyping}
          stepText={chat.stepText}
          onSend={chat.send}
          onClose={() => setOpen(false)}
          onBackToAI={chat.backToAI}
        />
      )}
      {!open && (
        <button className="trig" onClick={() => setOpen(true)} aria-label="打开聊天">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" />
          </svg>
          {chat.messages.length > 1 && <span className="badge">{chat.messages.length}</span>}
        </button>
      )}
    </div>
  );
}
