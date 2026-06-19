import React, { useState, useEffect, useRef } from 'react';
import { 
  Cpu, 
  Send, 
  Trash2, 
  BookOpen, 
  CheckSquare, 
  AlertTriangle,
  User,
  Bot
} from 'lucide-react';
import { api } from '../utils/api';

function AICopilot() {
  const [messages, setMessages] = useState(() => {
    const saved = localStorage.getItem('copilot_messages');
    return saved ? JSON.parse(saved) : [];
  });
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [activeCitations, setActiveCitations] = useState([]);
  
  const messagesEndRef = useRef(null);

  useEffect(() => {
    localStorage.setItem('copilot_messages', JSON.stringify(messages));
    
    // Auto-update active citations to display in the right panel based on the last message
    const lastAssistantMsg = [...messages].reverse().find(m => m.role === 'assistant');
    if (lastAssistantMsg && lastAssistantMsg.citations) {
      setActiveCitations(lastAssistantMsg.citations);
    } else {
      setActiveCitations([]);
    }
  }, [messages]);

  useEffect(() => {
    // Scroll to bottom of chat
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userPrompt = input.trim();
    setInput('');
    
    const newMessages = [...messages, { role: 'user', content: userPrompt }];
    setMessages(newMessages);
    setLoading(true);

    const res = await api.ragChat(userPrompt);
    setLoading(false);

    if (res.success) {
      const data = res.data;
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: data.answer || 'No answer compiled.',
          citations: data.citations || []
        }
      ]);
    } else {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: `RAG Copilot failed to compile answer: ${res.error}`,
          citations: [],
          isError: true
        }
      ]);
    }
  };

  const handleClearHistory = () => {
    setMessages([]);
    setActiveCitations([]);
    localStorage.removeItem('copilot_messages');
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Header Banner */}
      <div className="header-banner" style={{ borderLeftColor: '#10b981', display: 'flex', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: 0 }}>
            <span className="pulsing-dot" style={{ backgroundColor: '#10b981' }}></span>
            <span>AI Copilot Technical Q&A</span>
          </h1>
          <p style={{ margin: '5px 0 0 0', color: '#94a3b8' }}>
            Chat with the diagnostics agent for engineering insights, OBD specs, and service manual guidelines.
          </p>
        </div>
        
        <button 
          className="btn btn-secondary" 
          onClick={handleClearHistory}
          disabled={messages.length === 0}
          style={{ padding: '8px 16px', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.9rem' }}
        >
          <Trash2 size={14} />
          <span>Clear Chat</span>
        </button>
      </div>

      {/* Split Pane Chat Layout */}
      <div className="split-pane">
        {/* Left Chat Thread Panel */}
        <div className="chat-panel">
          <div className="chat-messages">
            {messages.length === 0 && (
              <div style={{ margin: 'auto', textAlign: 'center', color: '#64748b', maxWidth: '350px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
                <Cpu size={36} color="#475569" />
                <strong style={{ color: '#cbd5e1' }}>Diagnostic Assistant Ready</strong>
                <p style={{ fontSize: '0.85rem', lineHeight: '1.4' }}>
                  Ask questions about fault logs, electrical layouts, or diagnostic repair steps.
                </p>
              </div>
            )}

            {messages.map((msg, idx) => (
              <div 
                key={idx} 
                className={`chat-msg ${msg.role}`}
                style={msg.isError ? { borderLeft: '4px solid var(--color-critical)' } : {}}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.85rem', fontWeight: 600, color: 'var(--color-primary)', marginBottom: '4px' }}>
                  {msg.role === 'user' ? (
                    <>
                      <User size={12} />
                      <span>Technician</span>
                    </>
                  ) : (
                    <>
                      <Bot size={12} style={{ color: '#10b981' }} />
                      <span style={{ color: '#10b981' }}>Sarathi AI</span>
                    </>
                  )}
                </div>
                <div style={{ wordBreak: 'break-word', fontSize: '0.95rem' }}>{msg.content}</div>
                
                {/* Citations counts indicator */}
                {msg.role === 'assistant' && msg.citations?.length > 0 && (
                  <span style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '6px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <BookOpen size={10} />
                    <span>Citations: {msg.citations.length} sources (details in side pane)</span>
                  </span>
                )}
              </div>
            ))}

            {loading && (
              <div className="chat-msg assistant" style={{ alignSelf: 'flex-start' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.85rem', fontWeight: 600, color: '#10b981', marginBottom: '4px' }}>
                  <Bot size={12} />
                  <span>Sarathi AI</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span className="pulsing-dot" style={{ backgroundColor: '#10b981' }}></span>
                  <span style={{ color: 'var(--color-text-muted)', fontStyle: 'italic' }}>Searching reference libraries...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={handleSendMessage} className="chat-input-area">
            <input 
              type="text" 
              className="input-control" 
              value={input} 
              onChange={(e) => setInput(e.target.value)} 
              placeholder="Ask about wiring diagrams, fault code test sequences..."
              disabled={loading}
              required
            />
            <button type="submit" className="btn btn-primary" disabled={loading || !input.trim()}>
              <Send size={16} fill="#070a13" />
            </button>
          </form>
        </div>

        {/* Right Citations Pane */}
        <div className="citation-panel">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '1.15rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '12px', marginBottom: '16px' }}>
            <BookOpen size={18} color="#10b981" />
            <span>Referenced Source Materials</span>
          </h3>

          {activeCitations.length === 0 ? (
            <div style={{ color: '#64748b', textAlign: 'center', padding: '60px 10px', fontSize: '0.9rem' }}>
              Select or check an AI response containing references to load the detailed source citations and excerpts.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {activeCitations.map((citation, idx) => (
                <div key={idx} className="citation-card">
                  <div style={{ display: 'flex', justifyItems: 'center', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.85rem' }}>
                    <span className="badge badge-normal" style={{ fontSize: '0.75rem', padding: '2px 8px', textTransform: 'capitalize' }}>
                      {citation.source_type?.replace(/_/g, ' ') || 'Document'}
                    </span>
                    {citation.page_number && (
                      <span style={{ color: 'var(--color-text-muted)', fontWeight: 500 }}>
                        Page {citation.page_number}
                      </span>
                    )}
                  </div>
                  <strong style={{ color: '#f8fafc', display: 'block', wordBreak: 'break-all', fontSize: '0.9rem', marginBottom: '8px' }}>
                    {citation.filename}
                  </strong>
                  <div style={{ color: '#cbd5e1', fontSize: '0.85rem', fontStyle: 'italic', background: 'rgba(0,0,0,0.2)', padding: '10px', borderRadius: '6px', borderLeft: '3px solid var(--color-primary)', lineHeight: '1.4' }}>
                    "{citation.snippet}"
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default AICopilot;
