import ChatWidget from "./components/ChatWidget";
import { askChat } from "./chatBus";

// 官网落地页（云启科技 · 卖云销CRM）+ AI 售前顾问浮窗
export default function App() {
  return (
    <div className="site">
      {/* ===== 导航 ===== */}
      <nav className="nav">
        <div className="nav-inner">
          <div className="logo">
            <span className="logo-mark">✨</span>云销 CRM
          </div>
          <div className="nav-links">
            <a href="#features">产品</a>
            <a href="#how">解决方案</a>
            <a href="#trust">客户案例</a>
            <a href="#hero">定价</a>
          </div>
          <div className="nav-cta">
            <a className="btn-ghost" href="http://localhost:5174/login" style={{ textDecoration: "none" }}>登录</a>
            <button className="btn-primary" onClick={() => askChat("我想免费试用云销 CRM")}>免费试用</button>
          </div>
        </div>
      </nav>

      {/* ===== Hero ===== */}
      <header className="hero" id="hero">
        <div className="hero-text">
          <h1>
            让每一次跟进
            <br />
            都更接近 <span className="grad">成交</span>
          </h1>
          <p className="hero-sub">
            云销 CRM 覆盖客户管理、订单同步、销售漏斗与数据分析，对接抖音、拼多多、淘宝与企业微信。
            24 小时在线的 AI 顾问，随时为您解答、推荐版本、生成报价。
          </p>
          <div className="hero-btns">
            <button className="btn-primary" onClick={() => askChat("我想免费试用云销 CRM")}>免费试用 →</button>
            <button className="btn-ghost" onClick={() => askChat("我想预约演示")}>预约演示</button>
          </div>
          <div className="hero-stats">
            <div><b>500+</b><span>企业选择</span></div>
            <div><b>98%</b><span>客户续费</span></div>
            <div><b>3 大</b><span>电商平台对接</span></div>
          </div>
        </div>
        <div className="hero-card">
          <div className="hero-card-hd">
            <span className="hero-dot" />
            <div><div className="hero-card-title">云销智能顾问</div><div className="hero-card-sub">在线 · 秒回</div></div>
          </div>
          <div className="hero-card-bd">
            <div className="mc ai"><div className="bub">您好！我是云销智能顾问，很高兴为您服务。</div></div>
            <div className="mc user"><div className="bub">我们是 80 人电商团队，想了解 CRM 报价</div></div>
            <div className="mc ai"><div className="bub">好的，为您推荐「云销 CRM 电商版」：</div></div>
            <div className="quote-mini">
              <div className="quote-mini-p">
                云销 CRM 电商版 <span className="tag-promo-sm">限时 9 折</span>
              </div>
              <div className="quote-mini-price">¥57,600<span className="quote-mini-orig">¥64,000</span>/年</div>
              <div className="quote-mini-d">80 人 × ¥800 · 批量折扣 · 送 3 个月增值包</div>
            </div>
            <div className="mc user"><div className="bub">好的，帮我预约个演示吧</div></div>
          </div>
        </div>
      </header>

      {/* ===== 信任条 ===== */}
      <div className="trust" id="trust">
        <div className="trust-inner">
          <span>对接 <b>抖音 / 拼多多 / 淘宝 / 企业微信</b></span>
          <span>数据 <b>银行级加密</b></span>
          <span>支持 <b>私有化部署</b></span>
          <span>7×24 <b>AI 顾问在线</b></span>
        </div>
      </div>

      {/* ===== 功能 ===== */}
      <section className="section" id="features">
        <h2 className="sec-title">一个平台，管好销售全流程</h2>
        <p className="sec-sub">客户管理 · 订单同步 · 销售漏斗 · 智能顾问</p>
        <div className="feat-grid">
          <div className="feat"><div className="feat-icon" style={{ background: "#EEF2FF" }}>🤖</div><h3>AI 智能顾问</h3><p>24 小时在线，自动解答产品问题、推荐版本、生成报价，从不错过任何意向。</p></div>
          <div className="feat"><div className="feat-icon" style={{ background: "#E0F2FE" }}>📦</div><h3>电商订单同步</h3><p>抖音、拼多多、淘宝订单实时同步，售后一体化管理，库存自动预警。</p></div>
          <div className="feat"><div className="feat-icon" style={{ background: "#D1FAE5" }}>📊</div><h3>销售漏斗</h3><p>线索→跟进→成交全流程可视化，主管看板定位流失环节，持续优化。</p></div>
          <div className="feat"><div className="feat-icon" style={{ background: "#FEF3C7" }}>🔒</div><h3>安全合规</h3><p>数据加密存储、操作审计留痕，支持私有化部署，满足企业合规要求。</p></div>
        </div>
      </section>

      {/* ===== 三步 ===== */}
      <section className="section" id="how">
        <h2 className="sec-title">三步上手，当天开始跟单</h2>
        <p className="sec-sub">导入 → 跟进 → 成交</p>
        <div className="flow">
          <div className="step"><h3>导入客户</h3><p>一键导入现有客户，或接入电商订单自动建档，无需手动录入。</p></div>
          <div className="step"><h3>跟进转化</h3><p>AI 协助跟单，自动提醒待跟进客户，起草回复，销售只跟值得跟的人。</p></div>
          <div className="step"><h3>成交分析</h3><p>漏斗看板 + 成交报表，一眼看清哪里流失，哪里值得加大投入。</p></div>
        </div>
      </section>

      {/* ===== CTA ===== */}
      <div className="cta-band">
        <h2>免费试用云销 CRM，14 天全功能</h2>
        <p>现在注册，AI 顾问立即为您服务，2 小时完成上线</p>
        <button className="btn-white" onClick={() => askChat("我想免费试用云销 CRM")}>免费试用 →</button>
      </div>

      {/* ===== 页脚 ===== */}
      <footer className="foot">
        <div className="foot-inner">
          <span>© 2026 云启科技 · 云销 CRM</span>
          <span>产品 | 解决方案 | 客户案例 | 联系我们</span>
        </div>
      </footer>

      <ChatWidget />
    </div>
  );
}
