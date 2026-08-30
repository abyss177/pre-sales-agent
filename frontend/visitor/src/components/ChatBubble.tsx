import type { ChatMessage } from "../types";
import QuoteCard from "./QuoteCard";

// 消息气泡：文字 / 报价卡 / 质检提示 / 转人工
export default function ChatBubble({ msg }: { msg: ChatMessage }) {
  // 转人工系统提示（已接上 = 不再转圈）
  if (msg.transfer) {
    if (msg.transferDone) {
      return (
        <div className={msg.transferDoneByAI ? "transfer ai-done" : "transfer done"}>
          {msg.transferDoneByAI ? (
            "人工顾问暂未接入，AI 顾问先为您服务"
          ) : (
            <>
              <span className="ok">✓</span>
              已为您转接人工顾问，人工顾问正在为您服务
            </>
          )}
        </div>
      );
    }
    return (
      <div className="transfer">
        <span className="spin" />
        正在为您转接人工顾问…
      </div>
    );
  }

  // 系统提示（居中灰字，如"人工服务已结束，回到 AI 模式"）
  if (msg.role === "system") {
    return (
      <div className="sys-line">
        {msg.content}
        <div className="time" style={{ textAlign: "center" }}>{msg.time}</div>
      </div>
    );
  }

  // 质检提示
  if (msg.qcTip) {
    const block = msg.qcTip.verdict !== "PASS";
    return (
      <div className="qc-row">
        <div className={block ? "qc-tip warn" : "qc-tip"}>
          {block ? "⚠" : "🛡"} {msg.qcTip.reason}
        </div>
        <div className="time">{msg.time}</div>
      </div>
    );
  }

  // 报价卡（独立消息，不带头像气泡）
  if (msg.quote) {
    return (
      <div className="quote-row">
        <QuoteCard quote={msg.quote} />
        <div className="time">{msg.time}</div>
      </div>
    );
  }

  // 普通文字消息（含人工顾问回复）
  const isUser = msg.role === "user";
  const isHuman = msg.role === "human";
  return (
    <div className={isUser ? "msg user" : "msg ai"}>
      {!isUser && <div className="avatar">{isHuman ? "👤" : "✨"}</div>}
      <div className={isUser ? "msg-body user" : "msg-body"}>
        <div className="bubble">
          {isHuman && <div className="human-tag">人工顾问</div>}
          {msg.content}
        </div>
        <div className="time">{msg.time}</div>
      </div>
    </div>
  );
}
