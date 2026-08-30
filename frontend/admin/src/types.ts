export type Role = "admin" | "ops" | "sales" | "qa" | "manager";

export interface UserInfo {
  id: number;
  username: string;
  name: string;
  role: Role;
}

// 会话
export interface Conversation {
  id: number;
  status: "active" | "closed" | "transferred";
  visitor_id: string;
  source_page: string;
  last_message: string;
  intent_score: number | null;
  transferred: boolean;
}

export interface MessageItem {
  id: number;
  role: string;
  content: string;
  agent_type: string;
  intent_score: number | null;
}

// 知识库
export interface KnowledgeDoc {
  id: number;
  name: string;
  file_type: string;
  status: string;
  chunk_count: number;
  error_msg: string;
}

// 报价
export interface QuotationItem {
  id: number;
  session_id: number;
  product: string;
  original_price: number;
  discount_rate: number;
  final_price: number;
  status: string;
}

// 质检
export interface ComplianceRecordItem {
  id: number;
  session_id: number;
  verdict: string;
  check_detail: string;
  matched_word: string;
  action: string;
  review_status: string;
}

export interface BlockWordItem {
  id: number;
  word: string;
  category: string;
  severity: string;
  is_active: boolean;
}

export interface UserRow {
  id: number;
  username: string;
  name: string;
  role: Role;
  is_active: boolean;
}
