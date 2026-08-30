"""集成测试：覆盖人工回话、报价状态、权限、知识库检索等接口。"""
import json
import urllib.request
import urllib.error


def call(method, url, data=None, token=None, timeout=45):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


B = "http://127.0.0.1:8000"
ok = True


def upload_file(url, token, filename, content):
    """multipart/form-data 上传文件。"""
    boundary = "----auditboundary123"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: text/markdown\r\n\r\n"
        f"{content}\r\n"
        f"--{boundary}--\r\n"
    ).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.status, json.loads(r.read())


def check(name, cond, detail=""):
    global ok
    print(("[PASS]" if cond else "[FAIL]"), name, detail)
    if not cond:
        ok = False


# 1. 健康
s, j = call("GET", B + "/health")
check("health", s == 200 and j["data"]["status"] == "ok", str(s))

# 2. admin 登录
s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": "admin", "password": "admin123"})
check("admin login", s == 200, f"role={j['data']['user']['role']}")
token = j["data"]["token"]

# 3. 模拟访客开会话
s, j = call("POST", B + "/api/v1/session/init", {"visitor_page": "/", "visitor_ua": "smoke"})
sid = j["data"]["session_id"]
check("session init", s == 200, f"sid={sid}")

# 4. 人工回话新接口
s, j = call(
    "POST", B + f"/api/v1/admin/conversations/{sid}/message",
    {"message": "您好，我是人工顾问小李，已为您安排好演示时间。"}, token,
)
check("human message send", s == 200 and j["data"]["message"]["role"] == "human", str(s))

# 5. 历史含 human 消息
s, j = call("GET", B + f"/api/v1/chat/history?session_id={sid}&limit=20")
roles = [m["role"] for m in j["data"]["messages"]]
check("history contains human", "human" in roles, str(roles))

# 6. 检索 source 字段
s, j = call("POST", B + "/api/v1/admin/knowledge/search-test",
            {"query": "云销CRM支持哪些平台", "top_k": 3}, token)
res = j["data"]["results"]
check("search-test has source", s == 200 and (not res or res[0].get("source") in ("vector", "keyword")),
      f"n={len(res)} source={res[0].get('source') if res else 'N/A'}")

# 7. 报价状态接口已注册（不存在 id → 404）
s, j = call("PUT", B + "/api/v1/admin/pricing/quotations/999999/status",
            {"status": "rejected"}, token)
check("quotation status route (404 ok)", s == 404, str(s))

# 8. 权限：qa 访问 knowledge → 403
s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": "qa1", "password": "qa123"})
qa_token = j["data"]["token"]
s, j = call("GET", B + "/api/v1/admin/knowledge/documents", None, qa_token)
check("qa->knowledge forbidden (403 ok)", s == 403, str(s))

# 9. 权限：sales 访问 dashboard → 应 200
s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": "sales1", "password": "sales123"})
sales_token = j["data"]["token"]
s, j = call("GET", B + "/api/v1/admin/dashboard/stats", None, sales_token)
check("sales->dashboard allowed (was 403)", s == 200, str(s))

# 10. 权限：manager 访问 dashboard/报价 → 应 200
s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": "manager", "password": "manager123"})
mgr_token = j["data"]["token"]
s, j = call("GET", B + "/api/v1/admin/dashboard/stats", None, mgr_token)
check("manager->dashboard allowed", s == 200, str(s))
s, j = call("GET", B + "/api/v1/admin/pricing/quotations", None, mgr_token)
check("manager->quotations allowed", s == 200, str(s))

# 11. 转人工闭环：接管后访客再发消息 → 路由给人工，不再跑 Agent
s, j = call("POST", B + "/api/v1/session/init", {"visitor_page": "/", "visitor_ua": "smoke2"})
sid2 = j["data"]["session_id"]
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid2, "message": "转人工"})
check("visitor transfer", s == 200 and j["data"]["next_step"] == "transfer_human", str(j["data"].get("next_step")))
s, j = call("POST", B + f"/api/v1/admin/conversations/{sid2}/message", {"message": "您好，我是小李"}, token)
check("sales reply (auto takeover)", s == 200, str(s))
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid2, "message": "那价格能再优惠点吗"})
check("visitor msg routed to human (no AI)", s == 200 and j["data"].get("routed_to_human") is True and j["data"]["reply"] == "", str(j["data"]))
s, j = call("GET", B + f"/api/v1/chat/history?session_id={sid2}&limit=20")
roles = [m["role"] for m in j["data"]["messages"]]
check("visitor msg saved in history", roles.count("user") >= 2, str(roles))
sess_info = j["data"].get("session")
check("history returns session owner", sess_info is not None and sess_info["owner_sales_id"] is not None, str(sess_info))

# 12. 预警：客户最后消息未回复 → 铃铛 alerts 应含该会话
s, j = call("GET", B + "/api/v1/admin/dashboard/alerts", None, token)
alert_titles = [a["title"] for a in j["data"]["alerts"]]
check("alerts contains owned new-msg", any(f"会话 #{sid2}" in t for t in alert_titles), str(alert_titles))

# 13. 核心 bug 回归：第二条 human 消息必须带 id、能被访客轮询取到
s, j = call("POST", B + f"/api/v1/admin/conversations/{sid2}/message", {"message": "价格可以给您申请9折"}, token)
check("sales reply 2", s == 200, str(s))
s, j = call("GET", B + f"/api/v1/chat/history?session_id={sid2}&limit=50")
humans = [m for m in j["data"]["messages"] if m["role"] == "human"]
check("both human msgs visible with ids", len(humans) >= 2 and all(isinstance(m.get("id"), int) for m in humans), str(humans))

# 14. 已接管再发转人工 → 幂等，直接路由给人工，不再重复进队列
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid2, "message": "转人工"})
check("re-transfer idempotent -> routed to human", s == 200 and j["data"].get("routed_to_human") is True, str(j["data"].get("next_step")))

# 15. 会话复用：session/init 带旧 id → 返回同一会话（刷新页面不丢对话）
s, j = call("POST", B + "/api/v1/session/init", {"session_id": sid2})
check("session reuse returns same id", s == 200 and j["data"]["session_id"] == sid2, str(j["data"]))

# 16. 人工结束通道：关闭后客户回到 AI 模式
s, j = call("POST", B + f"/api/v1/admin/conversations/{sid2}/close", None, token)
check("human close channel", s == 200 and j["data"]["status"] == "closed", str(j["data"]))
s, j = call("GET", B + f"/api/v1/chat/history?session_id={sid2}&limit=50")
roles = [m["role"] for m in j["data"]["messages"]]
sess_info = j["data"]["session"]
check("closed session owner cleared", sess_info is not None and sess_info["owner_sales_id"] is None, str(sess_info))
check("system close-msg in history", "system" in roles, str(roles))
# 访客再发消息 → 回到 AI 模式（不是路由给人工）
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid2, "message": "好的，我再看看"})
check("visitor back to AI mode", s == 200 and j["data"].get("routed_to_human") is not True, str(j["data"].get("next_step")))

# 17. 挂了转人工但无人接管：客户发消息 → AI 服务（不再卡死）
s, j = call("POST", B + "/api/v1/session/init", {"visitor_page": "/", "visitor_ua": "smoke3"})
sid3 = j["data"]["session_id"]
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid3, "message": "转人工"})
check("transfer-request sets transferred", j["data"]["next_step"] == "transfer_human", str(j["data"].get("next_step")))
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid3, "message": "那产品功能介绍一下"})
check("transferred-no-owner -> AI serves", s == 200 and j["data"].get("routed_to_human") is not True and bool(j["data"].get("reply")), str(j["data"].get("next_step")))

# 18. 访客主动放弃人工（back-to-ai 逃生按钮/关键词）
s, j = call("POST", B + "/api/v1/session/init", {"visitor_page": "/", "visitor_ua": "smoke4"})
sid4 = j["data"]["session_id"]
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid4, "message": "转人工"})
s, j = call("POST", B + f"/api/v1/admin/conversations/{sid4}/message", {"message": "您好，我是人工"}, token)
s, j = call("GET", B + f"/api/v1/chat/history?session_id={sid4}&limit=10")
check("sid4 taken over", j["data"]["session"]["owner_sales_id"] is not None, str(j["data"]["session"]))
s, j = call("POST", B + "/api/v1/chat/back-to-ai", {"session_id": sid4})
check("back-to-ai releases owner", s == 200 and j["data"]["owner_sales_id"] is None, str(j["data"]))
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sid4, "message": "算了还是AI吧"})
check("after back-to-ai -> AI serves", s == 200 and j["data"].get("routed_to_human") is not True, str(j["data"].get("next_step")))

# ================= 综合审计：认证 / 角色 / CRUD =================

# ---- 认证边界 ----
s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": "admin", "password": "wrong"})
check("login wrong password 401", s == 401, str(s))
s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": "ghost", "password": "x"})
check("login unknown user 401", s == 401, str(s))
s, j = call("GET", B + "/api/v1/admin/auth/me")
check("me without token 401", s == 401, str(s))
s, j = call("GET", B + "/api/v1/admin/auth/me", None, token)
check("me with token 200", s == 200 and j["data"]["username"] == "admin", str(s))

# 建一个 ops 用户（seed 里没有 ops，用唯一名避免重跑冲突）
import uuid as _uuid
u6 = _uuid.uuid4().hex[:6]
ops_name = f"opstest_{u6}"
s, j = call("POST", B + "/api/v1/admin/users",
            {"username": ops_name, "password": "opstest123", "name": "运营测试", "role": "ops"}, token)
check("create ops user", s == 200, str(s))

# ---- 角色权限矩阵 ----
tok = {}
for uname, pwd in [("admin", "admin123"), ("manager", "manager123"),
                   ("sales1", "sales123"), ("qa1", "qa123"), (ops_name, "opstest123")]:
    s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": uname, "password": pwd})
    tok[uname] = j["data"]["token"] if s == 200 else None
    check(f"login {uname}", s == 200, str(s))


def role_check(label, url, allowed, tok_map, method="GET", payload=None):
    for uname, t in tok_map.items():
        if not t:
            continue
        s, j = call(method, B + url, payload, t)
        exp = 200 if uname in allowed else 403
        check(f"perm {label} as {uname}", s == exp, f"{s}")


ALL_FIVE = {"admin", ops_name, "manager", "sales1", "qa1"}
role_check("dashboard.stats", "/api/v1/admin/dashboard/stats", ALL_FIVE, tok)
role_check("knowledge.list", "/api/v1/admin/knowledge/documents", {"admin", ops_name, "manager"}, tok)
role_check("pricing.config", "/api/v1/admin/pricing/config", {"admin", ops_name, "manager"}, tok)
role_check("compliance.records", "/api/v1/admin/compliance/records", {"admin", "qa1"}, tok)
role_check("users.list", "/api/v1/admin/users", {"admin"}, tok)
role_check("conversations.list", "/api/v1/admin/conversations", ALL_FIVE, tok)

# 接手权限：sales/admin/ops/manager 允许，qa 拒绝
s, j = call("POST", B + "/api/v1/session/init", {"visitor_page": "/", "visitor_ua": "perm"})
sidp = j["data"]["session_id"]
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sidp, "message": "转人工"})
for uname, t in tok.items():
    if not t:
        continue
    s, _ = call("POST", B + f"/api/v1/admin/conversations/{sidp}/takeover", None, t)
    exp = 200 if uname in ("sales1", "admin", ops_name, "manager") else 403
    check(f"perm takeover as {uname}", s == exp, str(s))

# ---- 知识库 CRUD ----
import uuid as _uuid
u6 = _uuid.uuid4().hex[:6]
s, j = upload_file(B + "/api/v1/admin/knowledge/upload", token,
                   f"audit_{u6}.md", "# 云销CRM\n支持抖音、拼多多、淘宝订单同步。")
check("kb upload", s == 200, str(j.get("data", {}).get("document_id")))
docid = j["data"]["document_id"]
s, j = call("GET", B + "/api/v1/admin/knowledge/documents", None, token)
check("kb list contains uploaded", any(d["id"] == docid for d in j["data"]["documents"]), str(docid))
s, j = call("POST", B + "/api/v1/admin/knowledge/search-test", {"query": "抖音同步", "top_k": 2}, token)
check("kb search works", s == 200 and isinstance(j["data"]["results"], list), str(s))
s, j = call("DELETE", B + f"/api/v1/admin/knowledge/documents/{docid}", None, token)
check("kb delete", s == 200, str(s))
s, j = call("GET", B + "/api/v1/admin/knowledge/documents", None, token)
check("kb deleted gone", all(d["id"] != docid for d in j["data"]["documents"]), str(docid))

# ---- 报价管理 CRUD ----
s, j = call("GET", B + "/api/v1/admin/pricing/config", None, token)
cfg0 = j["data"]["config"][0]
old_price = cfg0["base_price"]
s, j = call("PUT", B + "/api/v1/admin/pricing/config", {"id": cfg0["id"], "base_price": 999}, token)
check("pricing update", s == 200, str(s))
s, j = call("PUT", B + "/api/v1/admin/pricing/config", {"id": cfg0["id"], "base_price": old_price}, token)
check("pricing revert", s == 200, str(s))
pn = f"audit促销{u6}"
s, j = call("POST", B + "/api/v1/admin/pricing/promotions",
            {"name": pn, "product_code": "ecommerce", "discount_extra": 0.92,
             "gift_description": "审计赠品", "valid_from": "2026-09-01 00:00:00",
             "valid_to": "2026-09-30 23:59:59"}, token)
check("promo create", s == 200, str(s))
s, j = call("GET", B + "/api/v1/admin/pricing/promotions", None, token)
promos = [p for p in j["data"]["promotions"] if p["name"] == pn]
check("promo listed with validity", len(promos) == 1 and promos[0]["valid_from"], str(promos))
if promos:
    s, j = call("DELETE", B + f"/api/v1/admin/pricing/promotions/{promos[0]['id']}", None, token)
    check("promo delete", s == 200, str(s))

# ---- 质检 CRUD ----
wn = f"audit词{u6}"
s, j = call("POST", B + "/api/v1/admin/compliance/block-words",
            {"word": wn, "category": "absolute", "severity": "medium"}, token)
check("word create", s == 200, str(s))
s, j = call("GET", B + "/api/v1/admin/compliance/block-words", None, token)
words = [x for x in j["data"]["words"] if x["word"] == wn]
check("word listed with severity", len(words) == 1 and words[0]["severity"] == "medium", str(words))
if words:
    wid = words[0]["id"]
    s, j = call("PUT", B + f"/api/v1/admin/compliance/block-words/{wid}",
                {"severity": "low", "is_active": False}, token)
    check("word update", s == 200, str(s))
    s, j = call("DELETE", B + f"/api/v1/admin/compliance/block-words/{wid}", None, token)
    check("word delete", s == 200, str(s))

# ---- 用户 CRUD ----
un = f"audituser{u6}"
s, j = call("POST", B + "/api/v1/admin/users",
            {"username": un, "password": "p123456", "name": "审计用户", "role": "sales"}, token)
check("user create", s == 200, str(s))
s, j = call("GET", B + "/api/v1/admin/users", None, token)
users = [x for x in j["data"]["users"] if x["username"] == un]
check("user listed", len(users) == 1, str(users))
if users:
    uid = users[0]["id"]
    s, j = call("PUT", B + f"/api/v1/admin/users/{uid}", {"role": "qa", "is_active": False}, token)
    check("user update role+disable", s == 200, str(s))
    s, j = call("POST", B + "/api/v1/admin/auth/login", {"username": un, "password": "p123456"})
    check("disabled user login 403", s == 403, str(s))
    s, j = call("PUT", B + f"/api/v1/admin/users/{uid}", {"is_active": True}, token)
    check("user re-enable", s == 200, str(s))

# ---- 逃生关键词：客户发"退出人工" → 释放回 AI ----
s, j = call("POST", B + "/api/v1/session/init", {"visitor_page": "/", "visitor_ua": "escape"})
sidk = j["data"]["session_id"]
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sidk, "message": "转人工"})
s, j = call("POST", B + f"/api/v1/admin/conversations/{sidk}/message", {"message": "您好，人工已接入"}, token)
s, j = call("POST", B + "/api/v1/chat/send", {"session_id": sidk, "message": "退出人工"})
check("escape keyword releases", s == 200 and j["data"].get("routed_to_human") is not True, str(j["data"].get("next_step")))
s, j = call("GET", B + f"/api/v1/chat/history?session_id={sidk}&limit=10")
check("owner released after keyword", j["data"]["session"]["owner_sales_id"] is None, str(j["data"]["session"]))
check("release system note present", "system" in [m["role"] for m in j["data"]["messages"]],
      str([m["role"] for m in j["data"]["messages"]]))

print("\n" + ("ALL PASS" if ok else "HAS FAILURES, see above"))
