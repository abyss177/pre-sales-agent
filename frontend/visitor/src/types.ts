// 与后端接口对应的类型定义

export interface PriceRow {
  item: string;
  unit_price: number;
  qty: number;
  amount: number;
}

export interface Quotation {
  id?: number;
  product: string;
  product_code?: string;
  price_per_user: number;
  headcount: number;
  subtotal: number;
  discount_rate: number;
  discount_reason: string;
  final_price: number;
  promotions: string[];
  price_breakdown: PriceRow[];
  explanation_text: string;
  valid_until: string;
}

export interface ComplianceResult {
  verdict: "PASS" | "WARN" | "BLOCK";
  checks: Array<{ check_type: string; passed: boolean; detail: string; matched_word?: string }>;
  block_reason: string;
  final_output: string;
  compliance_score: number;
}

export interface AgentResult {
  reply: string;
  intent_score?: number | null;
  intent?: string;
  recommendation?: string;
  requirements?: Record<string, unknown>;
  requirements_complete?: boolean;
  quotation?: Quotation | null;
  compliance?: ComplianceResult | null;
  next_step?: string;
  message_id?: number;
  transfer?: boolean;
  routed_to_human?: boolean;
}

// 前端聊天消息模型（渲染用）
export interface ChatMessage {
  id: number;
  role: "user" | "ai" | "human" | "system";
  content: string;
  quote?: Quotation | null;
  qcTip?: { verdict: string; reason: string } | null;
  transfer?: boolean;
  transferDone?: boolean;
  transferDoneByAI?: boolean;
  time: string;
}
