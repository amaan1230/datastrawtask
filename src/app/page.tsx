'use client';

import React, { useState, useEffect } from 'react';
import { 
  Sparkles, Check, Edit3, AlertTriangle, CheckCircle, 
  RefreshCw, User, Folder, ArrowRight, Database, 
  Lock, Key, Send, HelpCircle, ShieldAlert
} from 'lucide-react';
import { BrandInfo, Policy } from '@/lib/kb';
import { LogEntry } from '@/lib/db';

interface CustomerScenario {
  id: string;
  name: string;
  label: string;
  description: string;
  phone: string;
  email: string;
  message: string;
  orderInfo: {
    orderId: string;
    orderDate: string;
    deliveryDate: string;
    status: string;
    items: string;
  };
}

const SCENARIOS: Record<string, CustomerScenario[]> = {
  glow_organics: [
    {
      id: 'go_happy',
      name: 'Jane Sharma',
      label: 'Broken Bottle (Within Policy - 5 hours ago)',
      description: 'Customer reports a broken glass serum bottle delivered today.',
      phone: '+91 98765 43210',
      email: 'jane.sharma@gmail.com',
      message: 'My order was delivered but the bottle is broken. What can I do?',
      orderInfo: {
        orderId: 'GLOW-4902',
        orderDate: '2026-08-22',
        deliveryDate: '2026-08-25', // Today (5 hours ago)
        status: 'Delivered',
        items: '1x Organic Vitamin C Serum (50ml)'
      }
    },
    {
      id: 'go_violation',
      name: 'Priyah Patel',
      label: 'Refund Request (Violating Policy - 20 days ago)',
      description: 'Customer requests a refund on a serum delivered 20 days ago (limit is 14 days, damage is 48 hours).',
      phone: '+91 98111 22233',
      email: 'priyah.patel@yahoo.com',
      message: 'I received this 20 days ago. The bottle is broken. Can I get a refund?',
      orderInfo: {
        orderId: 'GLOW-1192',
        orderDate: '2026-08-01',
        deliveryDate: '2026-08-05', // 20 days ago
        status: 'Delivered',
        items: '1x Hydrating Rose Water Mist'
      }
    }
  ],
  hydroflask_india: [
    {
      id: 'hf_happy',
      name: 'Aarav Mehta',
      label: 'Broken Cap (Within Policy - 2 days ago)',
      description: 'Customer reports a broken flask cap delivered 2 days ago (within 7 days limit).',
      phone: '+91 99999 88888',
      email: 'aarav.mehta@outlook.com',
      message: 'My order was delivered but the bottle is broken. What can I do?',
      orderInfo: {
        orderId: 'HF-9038',
        orderDate: '2026-08-20',
        deliveryDate: '2026-08-23', // 2 days ago
        status: 'Delivered',
        items: '1x HydroFlask 32oz Wide Mouth (Teal)'
      }
    },
    {
      id: 'hf_violation',
      name: 'Dev Kapoor',
      label: 'Broken Cap (Violating Policy - 36 days ago)',
      description: 'Customer wants a replacement for a broken cap delivered 36 days ago (limit is 7 days).',
      phone: '+91 95555 44444',
      email: 'dev.kapoor@gmail.com',
      message: 'I bought this flask over a month ago. The cap has cracked. Can I get a replacement cap or refund?',
      orderInfo: {
        orderId: 'HF-8012',
        orderDate: '2026-07-15',
        deliveryDate: '2026-07-20', // 36 days ago
        status: 'Delivered',
        items: '1x HydroFlask 21oz Standard Mouth (Cobalt)'
      }
    }
  ],
  purebrew_coffee: [
    {
      id: 'pb_happy',
      name: 'Neha Roy',
      label: 'Torn Bag (Within Policy - 1 day ago)',
      description: 'Customer reports coffee beans bag arrived torn 1 day ago (within 3 days limit).',
      phone: '+91 91234 56789',
      email: 'neha.roy@gmail.com',
      message: 'My order just arrived, but the coffee bag is torn and the beans spilled everywhere. Can I get a replacement?',
      orderInfo: {
        orderId: 'PB-7741',
        orderDate: '2026-08-22',
        deliveryDate: '2026-08-24', // 1 day ago
        status: 'Delivered',
        items: '2x Dark Roast Mysore Espresso Blend (250g)'
      }
    },
    {
      id: 'pb_violation',
      name: 'Siddharth Sen',
      label: 'Stale Beans Return (Violating Policy - Coffee Beans Non-Returnable)',
      description: 'Customer wants a refund on stale beans delivered 10 days ago (coffee beans non-returnable, limit is 3 days).',
      phone: '+91 93333 22211',
      email: 'sid.sen@icloud.com',
      message: 'The bag of coffee beans I bought is stale and tasted flat. Can I return it for a refund? I opened it today.',
      orderInfo: {
        orderId: 'PB-5192',
        orderDate: '2026-08-12',
        deliveryDate: '2026-08-15', // 10 days ago
        status: 'Delivered',
        items: '1x Single Origin Arabica - Chikmagalur (500g)'
      }
    }
  ]
};

export default function AgentDashboard() {
  const [brands, setBrands] = useState<{ id: string; name: string; description: string }[]>([]);
  const [activeBrandId, setActiveBrandId] = useState<string>('glow_organics');
  const [activeBrandInfo, setActiveBrandInfo] = useState<BrandInfo | null>(null);
  
  // Scenario Selection State
  const [selectedScenarioIndex, setSelectedScenarioIndex] = useState<number>(0);
  const currentScenario = SCENARIOS[activeBrandId]?.[selectedScenarioIndex] || SCENARIOS.glow_organics[0];

  // API Key State
  const [geminiApiKey, setGeminiApiKey] = useState<string>('');
  
  // Dashboard Core State
  const [suggestion, setSuggestion] = useState<string>('');
  const [retrievedContext, setRetrievedContext] = useState<string>('');
  const [guardrailsTriggered, setGuardrailsTriggered] = useState<boolean>(false);
  const [guardrailDetails, setGuardrailDetails] = useState<string>('');
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  
  // Logs state
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [activeLogId, setActiveLogId] = useState<string | null>(null);
  const [logStatus, setLogStatus] = useState<'pending' | 'edited' | 'approved' | null>(null);

  // Load brands on mount
  useEffect(() => {
    async function loadBrands() {
      try {
        const res = await fetch('/api/kb');
        const data = await res.json();
        setBrands(data);
      } catch (err) {
        console.error('Error fetching brands:', err);
      }
    }
    loadBrands();
    loadAuditLogs();
  }, []);

  // Load brand details when brand changes
  useEffect(() => {
    async function loadBrandDetails() {
      try {
        const res = await fetch(`/api/kb?brandId=${activeBrandId}`);
        const data = await res.json();
        setActiveBrandInfo(data);
        // Reset state when brand changes
        setSelectedScenarioIndex(0);
        setSuggestion('');
        setRetrievedContext('');
        setGuardrailsTriggered(false);
        setGuardrailDetails('');
        setActiveLogId(null);
        setLogStatus(null);
      } catch (err) {
        console.error('Error loading brand details:', err);
      }
    }
    loadBrandDetails();
  }, [activeBrandId]);

  // Load audit logs from database
  async function loadAuditLogs() {
    try {
      const res = await fetch('/api/log-action');
      if (res.ok) {
        const data = await res.json();
        setLogs(data);
      }
    } catch (err) {
      console.error('Error loading audit logs:', err);
    }
  }

  // AI Generation trigger
  async function generateAIResponse() {
    setIsGenerating(true);
    setSuggestion('');
    setGuardrailsTriggered(false);
    setGuardrailDetails('');
    setActiveLogId(null);
    setLogStatus(null);

    try {
      const response = await fetch('/api/generate-reply', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          // Pass API key if configured
          'Gemini-Api-Key': geminiApiKey,
        },
        body: JSON.stringify({
          brandId: activeBrandId,
          customerName: currentScenario.name,
          customerMessage: currentScenario.message,
          orderInfo: currentScenario.orderInfo,
        }),
      });

      if (!response.ok) {
        throw new Error('API returned an error generating response');
      }

      const data = await response.json();
      setSuggestion(data.response);
      setRetrievedContext(data.retrievedContext);
      setGuardrailsTriggered(data.guardrailsTriggered);
      setGuardrailDetails(data.guardrailDetails);

      // Log initial generation in Database (SQLite)
      const logRes = await fetch('/api/log-action', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          brand: data.brandName,
          customerName: currentScenario.name,
          customerMessage: currentScenario.message,
          retrievedContext: data.retrievedContext,
          aiResponse: data.response,
        }),
      });

      if (logRes.ok) {
        const loggedData = await logRes.json();
        setActiveLogId(loggedData.id);
        setLogStatus('pending');
        loadAuditLogs();
      }
    } catch (err) {
      console.error(err);
      setSuggestion('Error generating response. Please check endpoint status or try again.');
    } finally {
      setIsGenerating(false);
    }
  }

  // Handle agent editing suggestion
  function handleEditSuggestion(e: React.ChangeEvent<HTMLTextAreaElement>) {
    const updatedVal = e.target.value;
    setSuggestion(updatedVal);
    
    if (activeLogId) {
      setLogStatus('edited');
    }
  }

  // Handle response approval
  async function approveResponse() {
    if (!activeLogId) return;

    try {
      const res = await fetch('/api/log-action', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          id: activeLogId,
          agentEditedResponse: logStatus === 'edited' ? suggestion : undefined,
          finalResponse: suggestion,
          status: 'approved',
        }),
      });

      if (res.ok) {
        setLogStatus('approved');
        loadAuditLogs();
        alert('Reply successfully approved and logged to database!');
      }
    } catch (err) {
      console.error('Error approving response:', err);
    }
  }

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="brand-title">
          <div className="brand-logo-icon">DS</div>
          <span>Datastraw CX Reply Assistant</span>
        </div>
        <div className="header-meta">
          <div className="api-key-input-container">
            <Key size={14} className="text-muted" />
            <input 
              type="password" 
              placeholder="Optional: Enter Gemini API Key..." 
              className="api-key-input"
              value={geminiApiKey}
              onChange={(e) => setGeminiApiKey(e.target.value)}
            />
            {geminiApiKey && <span className="badge-ai" style={{fontSize: '0.6rem'}}>API ACTIVE</span>}
          </div>
          <div className="status-indicator">
            <div className="status-dot"></div>
            <span>Agent Active</span>
          </div>
        </div>
      </header>

      {/* Main Grid Workspace */}
      <div className="dashboard-grid">
        
        {/* Left Sidebar: Brands & Scenarios */}
        <aside className="dashboard-panel">
          <div className="panel-header">
            <span className="panel-title"><Folder size={16} /> Brands Selection</span>
          </div>
          <div className="panel-body">
            <div className="brand-select-list">
              {brands.map((brand) => (
                <button
                  key={brand.id}
                  className={`brand-card ${activeBrandId === brand.id ? 'active' : ''}`}
                  onClick={() => setActiveBrandId(brand.id)}
                >
                  <div className="brand-card-title">{brand.name}</div>
                  <div className="brand-card-desc">{brand.description}</div>
                </button>
              ))}
            </div>

            <div style={{ marginTop: '2rem', borderTop: '1px solid var(--border-glass)', paddingTop: '1.5rem' }}>
              <span className="panel-title" style={{ marginBottom: '1rem', display: 'block' }}>
                <User size={16} /> Customer Scenarios
              </span>
              <div className="brand-select-list">
                {SCENARIOS[activeBrandId]?.map((scen, idx) => (
                  <button
                    key={scen.id}
                    className={`brand-card ${selectedScenarioIndex === idx ? 'active' : ''}`}
                    onClick={() => {
                      setSelectedScenarioIndex(idx);
                      setSuggestion('');
                      setRetrievedContext('');
                      setGuardrailsTriggered(false);
                      setGuardrailDetails('');
                      setActiveLogId(null);
                      setLogStatus(null);
                    }}
                  >
                    <div className="brand-card-title">{scen.name}</div>
                    <div className="brand-card-desc" style={{ fontWeight: 500, color: 'var(--text-primary)', marginBottom: '0.2rem' }}>
                      {scen.label}
                    </div>
                    <div className="brand-card-desc">{scen.description}</div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </aside>

        {/* Central Pane: Conversation History & Reply Box */}
        <main className="chat-workspace">
          
          {/* Chat Pane */}
          <div className="chat-history">
            {/* Customer order info banner */}
            <div className="customer-profile-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.8rem', borderBottom: '1px solid var(--border-glass)', paddingBottom: '0.5rem' }}>
                <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>Customer Profile & Order Info</div>
                <span className="policy-badge" style={{ backgroundColor: 'rgba(6, 182, 212, 0.15)', color: '#22d3ee' }}>
                  Order Status: {currentScenario.orderInfo.status}
                </span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
                <div className="profile-field">
                  <span className="field-label">Customer Name:</span>
                  <span className="field-value">{currentScenario.name}</span>
                </div>
                <div className="profile-field">
                  <span className="field-label">Order ID:</span>
                  <span className="field-value">{currentScenario.orderInfo.orderId}</span>
                </div>
                <div className="profile-field">
                  <span className="field-label">Delivery Date:</span>
                  <span className="field-value">{currentScenario.orderInfo.deliveryDate}</span>
                </div>
                <div className="profile-field">
                  <span className="field-label">Order Date:</span>
                  <span className="field-value">{currentScenario.orderInfo.orderDate}</span>
                </div>
                <div className="profile-field" style={{ gridColumn: 'span 2' }}>
                  <span className="field-label">Purchased Items:</span>
                  <span className="field-value">{currentScenario.orderInfo.items}</span>
                </div>
              </div>
            </div>

            {/* Conversation Messages */}
            <div className="message-bubble customer">
              <div>"{currentScenario.message}"</div>
              <div className="message-meta">
                <span>{currentScenario.name} (Customer)</span>
                <span>Today</span>
              </div>
            </div>

            {suggestion && (
              <div className="message-bubble ai-suggested">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem', borderBottom: '1px dashed rgba(255,255,255,0.05)', paddingBottom: '0.25rem' }}>
                  <span className="badge-ai">AI Suggestion</span>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                    Status: {logStatus === 'approved' ? 'Approved & Locked' : logStatus === 'edited' ? 'Agent Edited' : 'Draft Generated'}
                  </span>
                </div>
                <div style={{ whiteSpace: 'pre-wrap' }}>{suggestion}</div>
                <div className="message-meta">
                  <span>Assistant Generated</span>
                  <span>Just now</span>
                </div>
              </div>
            )}
          </div>

          {/* Prompt Action Area */}
          <div className="reply-workspace">
            {/* Guardrails Notification Display */}
            {suggestion && (
              <div className={`guardrail-alert ${guardrailsTriggered ? 'warning' : 'success'}`}>
                {guardrailsTriggered ? (
                  <>
                    <ShieldAlert size={18} className="guardrail-alert-icon" />
                    <div>
                      <strong>AI Guardrail Triggered:</strong> {guardrailDetails} 
                      <span style={{ display: 'block', marginTop: '0.2rem', color: 'rgba(251, 191, 36, 0.85)', fontSize: '0.75rem' }}>
                        *The AI response has been restricted to protect brand policy. Do not offer a standard refund/replacement.
                      </span>
                    </div>
                  </>
                ) : (
                  <>
                    <CheckCircle size={18} className="guardrail-alert-icon" />
                    <div>
                      <strong>Guardrail Check Passed:</strong> Request is within active policies. {guardrailDetails}
                    </div>
                  </>
                )}
              </div>
            )}

            {/* suggestion editor box */}
            {suggestion ? (
              <div className="ai-suggestion-box">
                <div className="suggestion-header">
                  <span className="suggestion-status">
                    <Edit3 size={14} /> Edit Assisted Reply
                  </span>
                  {logStatus && (
                    <span className={`audit-status ${logStatus}`}>
                      {logStatus.toUpperCase()}
                    </span>
                  )}
                </div>
                <textarea
                  className="reply-editor"
                  value={suggestion}
                  onChange={handleEditSuggestion}
                  disabled={logStatus === 'approved'}
                  placeholder="Review or edit generated reply..."
                />
              </div>
            ) : null}

            {/* Bottom buttons */}
            <div className="action-bar">
              <button 
                className="btn btn-secondary"
                onClick={() => {
                  setSuggestion('');
                  setRetrievedContext('');
                  setGuardrailsTriggered(false);
                  setGuardrailDetails('');
                  setActiveLogId(null);
                  setLogStatus(null);
                }}
                disabled={isGenerating || !suggestion}
              >
                Clear
              </button>

              <div style={{ display: 'flex', gap: '0.75rem' }}>
                <button 
                  className="btn btn-primary"
                  onClick={generateAIResponse}
                  disabled={isGenerating}
                >
                  {isGenerating ? (
                    <>
                      <RefreshCw size={16} className="animate-spin" /> Generating...
                    </>
                  ) : (
                    <>
                      <Sparkles size={16} /> {suggestion ? 'Regenerate Reply' : 'Generate Reply'}
                    </>
                  )}
                </button>

                {suggestion && (
                  <button 
                    className="btn btn-success"
                    onClick={approveResponse}
                    disabled={logStatus === 'approved'}
                  >
                    <Check size={16} /> {logStatus === 'approved' ? 'Approved' : 'Approve & Log'}
                  </button>
                )}
              </div>
            </div>
          </div>
        </main>

        {/* Right Sidebar: Brand Policy & Real-time Audit Logs */}
        <aside className="dashboard-panel">
          <div className="panel-header">
            <span className="panel-title"><Database size={16} /> Audit trail & Knowledge</span>
          </div>
          <div className="panel-body">
            
            {/* Active Policy Context */}
            <div className="info-section">
              <div className="info-section-title">
                <Lock size={14} className="text-muted" /> Brand Rules Context
              </div>
              {activeBrandInfo ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  {activeBrandInfo.policies.map((p) => (
                    <div key={p.id} style={{ borderBottom: '1px solid var(--border-glass)', paddingBottom: '0.5rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.25rem' }}>
                        <span style={{ fontWeight: 600, fontSize: '0.8rem' }}>{p.title}</span>
                        <span className="policy-badge" style={{ fontSize: '0.6rem' }}>{p.type}</span>
                      </div>
                      <p className="policy-content-text" style={{ fontSize: '0.75rem' }}>{p.content}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <span className="policy-content-text">Select a brand to view knowledge base rules.</span>
              )}
            </div>

            {/* Realtime Database Audit Log */}
            <div className="info-section">
              <div className="info-section-title">
                <Database size={14} className="text-muted" /> SQLite Database Logs
              </div>
              <div className="audit-list">
                {logs.length > 0 ? (
                  logs.map((log) => (
                    <div key={log.id} className="audit-card">
                      <div className="audit-meta">
                        <span className="audit-brand">{log.brand}</span>
                        <span className="audit-time">{new Date(log.timestamp).toLocaleTimeString()}</span>
                      </div>
                      <div className="audit-text" title={log.customerMessage}>
                        <strong>Msg:</strong> "{log.customerMessage}"
                      </div>
                      <div className="audit-text" title={log.finalResponse || log.aiResponse}>
                        <strong>Reply:</strong> "{log.finalResponse || log.aiResponse}"
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span className={`audit-status ${log.status}`}>
                          {log.status.toUpperCase()}
                        </span>
                        <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)' }}>
                          ID: {log.id.substring(4, 12)}...
                        </span>
                      </div>
                    </div>
                  ))
                ) : (
                  <span className="policy-content-text">No logged transactions found. Generate a reply to log database entry.</span>
                )}
              </div>
            </div>

          </div>
        </aside>

      </div>
    </div>
  );
}
