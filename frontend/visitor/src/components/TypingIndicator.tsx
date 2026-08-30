// 打字指示器 + 当前 Agent 步骤状态
export default function TypingIndicator({ stepText }: { stepText: string }) {
  return (
    <div className="typing-row">
      <div className="avatar">✨</div>
      <div className="typing-box">
        <div className="dots">
          <span />
          <span />
          <span />
        </div>
      </div>
      {stepText && <span className="step-text">{stepText}</span>}
    </div>
  );
}
