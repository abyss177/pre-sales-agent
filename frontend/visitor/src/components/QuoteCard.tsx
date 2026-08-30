import { useState } from "react";
import type { Quotation } from "../types";
import { acceptQuotation } from "../api";

// 报价富卡片：产品名 / 折后价 / 明细 / 有效期 / 接受报价
export default function QuoteCard({ quote }: { quote: Quotation }) {
  const [accepting, setAccepting] = useState(false);
  const [accepted, setAccepted] = useState(false);

  const onAccept = async () => {
    if (!quote.id || accepted) return;
    setAccepting(true);
    try {
      await acceptQuotation(quote.id);
      setAccepted(true);
    } catch {
      setAccepting(false);
    }
  };

  const discountRows = (quote.price_breakdown ?? []).filter((r) => r.amount < 0);
  const costRows = (quote.price_breakdown ?? []).filter((r) => r.amount >= 0);

  return (
    <div className="quote">
      <div className="quote-prod">
        <span className="quote-name">{quote.product}</span>
        {quote.promotions?.length ? <span className="tag-promo">限时折扣</span> : null}
      </div>
      <div className="quote-price">
        <span className="quote-final">¥{quote.final_price.toLocaleString()}</span>
        <span className="quote-orig">¥{quote.subtotal.toLocaleString()}</span>
        <span className="quote-unit">/年</span>
      </div>
      <div className="quote-detail">
        {costRows.map((r, i) => (
          <div className="d-row" key={i}>
            <span>{r.item}</span>
            <span className="amt">¥{r.amount.toLocaleString()}</span>
          </div>
        ))}
        {discountRows.map((r, i) => (
          <div className="d-row disc" key={i}>
            <span>{r.item}</span>
            <span className="amt">−¥{Math.abs(r.amount).toLocaleString()}</span>
          </div>
        ))}
        <div className="d-row total">
          <span>折后总价</span>
          <span className="amt">¥{quote.final_price.toLocaleString()}</span>
        </div>
      </div>
      <div className="quote-foot">
        <span className="quote-valid">有效期至 {quote.valid_until}</span>
        <button
          className={accepted ? "btn-accept accepted" : "btn-accept"}
          onClick={onAccept}
          disabled={accepting || accepted}
        >
          {accepted ? "已接受 ✓" : accepting ? "提交中…" : "接受报价"}
        </button>
      </div>
    </div>
  );
}
