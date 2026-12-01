"use client";

import { useState } from "react";
import {
  ArrowUpRight, Bot, ChevronDown, Command, Gauge, Heart,
  Menu, MessageCircle, MessageSquare, ShieldCheck, Sparkles,
  Users, X, Zap
} from "lucide-react";

const inviteUrl = "https://discord.com/oauth2/authorize?client_id=1492496068766732431&scope=bot%20applications.commands";

const features = [
  { icon: MessageCircle, title: "Desi entertainment", text: "Pakistani jokes, memes, roasts and community fun in one bot." },
  { icon: ShieldCheck, title: "Server tools", text: "A growing set of useful tools and controls for your community." },
  { icon: Sparkles, title: "Personalized setup", text: "Shape welcome messages, bot responses and the experience of your server." },
  { icon: Gauge, title: "One clear dashboard", text: "Manage your Desicord settings from a simple, organized control panel." }
];

const plans = [
  { name: "FREE", price: "Free", detail: "A great start for every community", items: ["Core Desicord commands", "Essential server settings", "Community features"], featured: false },
  { name: "PRO", price: "Coming soon", detail: "More control and customization", items: ["Advanced welcome customization", "More server settings", "Expanded feature limits"], featured: true },
  { name: "PREMIUM", price: "Coming soon", detail: "The complete community toolkit", items: ["Advanced automation", "More customization options", "Premium feature access"], featured: false }
];

export default function Home() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <main>
      <div className="ambient ambient-a" />
      <div className="ambient ambient-b" />
      <header className="site-header shell">
        <a className="brand" href="#" aria-label="Desicord home">
          <span className="brand-mark"><span>✦</span></span>
          <span>DESICORD</span>
        </a>
        <nav className={menuOpen ? "nav nav-open" : "nav"}>
          <a href="#features" onClick={() => setMenuOpen(false)}>Features</a>
          <a href="#dashboard" onClick={() => setMenuOpen(false)}>Dashboard</a>
          <a href="#plans" onClick={() => setMenuOpen(false)}>Plans</a>
          <a href="#community" onClick={() => setMenuOpen(false)}>Community</a>
        </nav>
        <div className="header-actions">
          <a className="button button-ghost header-login" href="#dashboard">Dashboard <ArrowUpRight size={15}/></a>
          <a className="button button-primary header-invite" href={inviteUrl} target="_blank" rel="noreferrer">Add to Discord <ArrowUpRight size={15}/></a>
        </div>
        <button className="menu-toggle" onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle menu">{menuOpen ? <X/> : <Menu/>}</button>
      </header>

      <section className="hero shell">
        <div className="hero-copy">
          <div className="eyebrow"><span className="status-dot"/> BUILT FOR COMMUNITIES, WITH A DESI HEART</div>
          <h1>Your server.<br/><span>Your vibe.</span><br/>One bot.</h1>
          <p className="hero-description">Bring a little desi energy to your Discord community. Memes, mazaq, useful tools and a growing dashboard — all in one place.</p>
          <div className="hero-buttons">
            <a className="button button-primary button-large" href={inviteUrl} target="_blank" rel="noreferrer"><Bot size={18}/> Add Desicord <ArrowUpRight size={16}/></a>
            <a className="button button-ghost button-large" href="#features">Explore features <span>↓</span></a>
          </div>
          <div className="hero-note"><span className="flag">🇵🇰</span><span>Made with desi spirit. Ready for your community.</span></div>
        </div>

        <div className="dashboard-visual" id="dashboard">
          <div className="visual-top"><div className="window-controls"><i/><i/><i/></div><span>DESICORD CONTROL CENTER</span><span className="visual-live"><b/> SYSTEM PREVIEW</span></div>
          <div className="visual-layout">
            <aside className="visual-sidebar">
              <div className="visual-logo">✦</div><span className="side-selected"><Gauge size={17}/></span><span><Command size={17}/></span><span><MessageSquare size={17}/></span><span><Users size={17}/></span>
            </aside>
            <div className="visual-main">
              <div className="visual-heading"><div><small>OVERVIEW</small><h3>Welcome to Desicord</h3></div><span className="server-select">Your server <ChevronDown size={13}/></span></div>
              <div className="stat-tiles">
                <div className="stat-tile"><span>CONNECTED SERVERS</span><strong>—</strong><small>Live bot data will appear here</small></div>
                <div className="stat-tile"><span>COMMUNITY MEMBERS</span><strong>—</strong><small>Synced from Discord</small></div>
              </div>
              <div className="visual-card">
                <div className="visual-card-head"><span>QUICK SETTINGS</span><span className="preview-label">PREVIEW</span></div>
                <div className="quick-row"><span><i className="quick-icon">✦</i> Welcome messages</span><b>Configure →</b></div>
                <div className="quick-row"><span><i className="quick-icon">☻</i> Commands & fun</span><b>Configure →</b></div>
                <div className="quick-row"><span><i className="quick-icon">⚙</i> Server preferences</span><b>Configure →</b></div>
              </div>
              <div className="visual-foot"><span><i/> Dashboard preview</span><span>LIVE DATA CONNECTS AFTER SETUP</span></div>
            </div>
          </div>
        </div>
      </section>

      <section className="trust-strip shell">
        <div><strong>01</strong><span>Pakistani at heart</span></div><div><strong>02</strong><span>Built for Discord</span></div><div><strong>03</strong><span>Made for communities</span></div><div><strong>04</strong><span>Growing with you</span></div>
      </section>

      <section className="section shell" id="features">
        <div className="section-heading"><div className="eyebrow">WHAT MAKES IT DESI</div><h2>More than a bot.<br/><span>A community sidekick.</span></h2><p>Everything starts with making your Discord server feel more alive. Here's what we're building into Desicord.</p></div>
        <div className="feature-grid">
          {features.map((feature, index) => { const Icon = feature.icon; return <article className="feature-card" key={feature.title}><div className="feature-number">0{index + 1}</div><div className="feature-icon"><Icon size={21}/></div><h3>{feature.title}</h3><p>{feature.text}</p><span className="feature-line"/></article>; })}
        </div>
      </section>

      <section className="stats-section">
        <div className="shell stats-inner">
          <div><div className="eyebrow">REAL COMMUNITY. REAL NUMBERS.</div><h2>Growing together,<br/><span>one server at a time.</span></h2><p>We will show live statistics directly from the Desicord bot and verified community reviews. No made-up numbers.</p></div>
          <div className="live-stats">
            <div className="live-stat"><span><Users size={16}/> SERVERS</span><strong>—</strong><small>Waiting for bot API connection</small></div>
            <div className="live-stat"><span><Heart size={16}/> COMMUNITY REVIEWS</span><strong>—</strong><small>Reviews will appear after launch</small></div>
            <div className="live-stat"><span><Zap size={16}/> BOT STATUS</span><strong className="status-pending">Connecting</strong><small>Live health check not connected yet</small></div>
          </div>
        </div>
      </section>

      <section className="section plans-section shell" id="plans">
        <div className="section-heading centered"><div className="eyebrow">SIMPLE PLANS, MORE POSSIBILITIES</div><h2>Start free.<br/><span>Upgrade when ready.</span></h2><p>Our planned tiers will let communities choose the level of customization they need.</p></div>
        <div className="plan-grid">
          {plans.map((plan) => <article className={plan.featured ? "plan-card plan-featured" : "plan-card"} key={plan.name}>{plan.featured && <span className="popular-tag">MOST POPULAR</span>}<span className="plan-name">{plan.name}</span><h3>{plan.price}</h3><p>{plan.detail}</p><ul>{plan.items.map(item => <li key={item}>{item}</li>)}</ul><span className="plan-availability">NOT AVAILABLE FOR PURCHASE YET</span></article>)}
        </div>
      </section>

      <section className="community-section shell" id="community">
        <div className="community-mark">🇵🇰</div><div><div className="eyebrow">JOIN THE COMMUNITY</div><h2>Bring the desi vibe to your server.</h2><p>Invite Desicord and be part of the journey.</p></div><a className="button button-primary" href={inviteUrl} target="_blank" rel="noreferrer">Invite Desicord <ArrowUpRight size={16}/></a>
      </section>

      <footer className="footer shell"><a className="brand" href="#"><span className="brand-mark"><span>✦</span></span><span>DESICORD</span></a><span>© {new Date().getFullYear()} Desicord. Built for communities.</span><a href={inviteUrl} target="_blank" rel="noreferrer">Add to Discord ↗</a></footer>
    </main>
  );
}
