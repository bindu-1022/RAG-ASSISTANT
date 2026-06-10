import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Database, ChevronDown, ChevronUp, AlertCircle, FileSpreadsheet, Sparkles } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { chatAPI } from '../utils/api';

export default function ChatWindow({ activeSessionId, onSessionTitleUpdate }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [systemHealth, setSystemHealth] = useState('healthy');
  
  // Track open states for citations drawer
  const [openCitations, setOpenCitations] = useState({});

  const messagesEndRef = useRef(null);

  // Load chat history when active session changes
  useEffect(() => {
    if (!activeSessionId) {
      setMessages([]);
      return;
    }
    
    const loadHistory = async () => {
      setError(null);
      setLoading(true);
      try {
        const history = await chatAPI.getSessionHistory(activeSessionId);
        setMessages(history);
      } catch (err) {
        console.error('Error fetching chat history:', err);
        setError('Failed to load message logs.');
      } finally {
        setLoading(false);
      }
    };

    loadHistory();
  }, [activeSessionId]);

  // Scroll to bottom on new message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const toggleCitation = (messageId) => {
    setOpenCitations(prev => ({
      ...prev,
      [messageId]: !prev[messageId]
    }));
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userQuestion = input.trim();
    setInput('');
    setError(null);
    setLoading(true);

    // 1. Instantly append user's question locally
    const dummyUserMsg = {
      id: Date.now(),
      role: 'user',
      content: userQuestion,
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, dummyUserMsg]);

    // 2. Append a placeholder assistant message that we will stream into
    const assistantMsgId = Date.now() + 1;
    const dummyAssistantMsg = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      sources: null,
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, dummyAssistantMsg]);

    try {
      const token = localStorage.getItem('token');
      // Execute the native fetch API to read Stream body
      const response = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          session_id: activeSessionId || null,
          question: userQuestion,
          top_k: 4
        })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData?.detail || 'Server encountered an error while processing.');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      
      let accumulatedText = '';
      let activeSession = activeSessionId;
      let finalSources = null;
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        
        // Save the last incomplete chunk to the buffer
        buffer = lines.pop();

        for (const line of lines) {
          const cleaned = line.trim();
          if (cleaned.startsWith('data: ')) {
            const dataStr = cleaned.slice(6);
            try {
              const data = JSON.parse(dataStr);
              
              if (data.type === 'session') {
                // Sent at the very beginning of the SSE stream
                activeSession = data.session_id;
                finalSources = data.sources;
                
                // If it's a new session, notify parent component to select it and update title
                if (!activeSessionId && activeSession) {
                  onSessionTitleUpdate(activeSession, userQuestion.substring(0, 40));
                }
              } 
              else if (data.type === 'token') {
                accumulatedText += data.content;
                // Live update the last message bubble content
                setMessages(prev => {
                  const updated = [...prev];
                  const idx = updated.findIndex(m => m.id === assistantMsgId);
                  if (idx !== -1) {
                    updated[idx] = {
                      ...updated[idx],
                      content: accumulatedText,
                      session_id: activeSession,
                      sources: finalSources
                    };
                  }
                  return updated;
                });
              } 
              else if (data.type === 'done') {
                // Streaming finished cleanly
              }
              else if (data.type === 'error') {
                throw new Error(data.content);
              }
            } catch (err) {
              console.error('Parsing SSE packet failed:', err);
            }
          }
        }
      }
    } catch (err) {
      console.error('RAG request failed:', err);
      setError(err.message || 'Unable to establish chat pipeline connection.');
      // Remove the dummy assistant bubble if it's empty
      setMessages(prev => prev.filter(m => m.id !== assistantMsgId));
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend(e);
    }
  };

  return (
    <div className="chat-window">
      {/* Top Header */}
      <div className="chat-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            background: 'rgba(168, 85, 247, 0.15)',
            borderRadius: '8px',
            padding: '6px',
            color: 'var(--accent-purple)'
          }}>
            <Bot size={18} />
          </div>
          <div>
            <span className="chat-header-title">
              {activeSessionId ? 'Interactive Grounded Chat' : 'Intelligence Engine'}
            </span>
          </div>
        </div>

        <div className="health-badge">
          <div className="health-dot" />
          <span>RAG Node Active</span>
        </div>
      </div>

      {/* Messages Scroll viewport */}
      <div className="messages-container">
        {messages.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">
              <Database size={48} />
            </div>
            <h3 className="empty-title">Enterprise RAG Workspace</h3>
            <p className="empty-subtitle">
              Ask questions anchored in your document index. The system utilizes semantic and keyword hybrid retrieval, fuses results, and reranks them to generate 100% grounded answers with source citations.
            </p>
            <div style={{ 
              display: 'flex', 
              gap: '10px', 
              marginTop: '10px',
              flexWrap: 'wrap',
              justifyContent: 'center'
            }}>
              {['What is the summary of financial results?', 'What are the security guidelines?', 'Generate an implementation checklist'].map((suggestion, i) => (
                <button
                  key={i}
                  onClick={() => setInput(suggestion)}
                  style={{
                    background: 'var(--bg-glass)',
                    border: '1px solid var(--border-light)',
                    borderRadius: '20px',
                    color: 'var(--text-secondary)',
                    padding: '8px 16px',
                    fontSize: '12px',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                  onMouseOver={e => {
                    e.currentTarget.style.borderColor = 'rgba(56, 189, 248, 0.3)';
                    e.currentTarget.style.color = 'var(--text-primary)';
                  }}
                  onMouseOut={e => {
                    e.currentTarget.style.borderColor = 'var(--border-light)';
                    e.currentTarget.style.color = 'var(--text-secondary)';
                  }}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => {
            const isUser = msg.role === 'user';
            return (
              <div 
                key={msg.id} 
                className={`message-bubble ${isUser ? 'user' : 'assistant'}`}
              >
                {/* Bubble Content */}
                <div className="markdown-body">
                  {isUser ? (
                    <p style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</p>
                  ) : (
                    <ReactMarkdown>{msg.content || '▋'}</ReactMarkdown>
                  )}
                </div>

                {/* Sources Citation Dashboard */}
                {!isUser && msg.sources && msg.sources.length > 0 && (
                  <div className="citations-wrapper">
                    <div 
                      className="citations-header"
                      onClick={() => toggleCitation(msg.id)}
                    >
                      <Database size={12} />
                      <span>Retrieved Citations ({msg.sources.length})</span>
                      {openCitations[msg.id] ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                    </div>

                    {openCitations[msg.id] && (
                      <div className="citations-drawer">
                        {msg.sources.map((src, idx) => (
                          <div key={idx} className="citation-card">
                            <div className="citation-meta">
                              <span style={{ display: 'flex', alignItems: 'center', gap: '4px', color: 'var(--text-primary)' }}>
                                <FileSpreadsheet size={10} />
                                {src.filename} {src.page ? `• Page ${src.page}` : ''}
                              </span>
                              {src.score && (
                                <span style={{ color: 'var(--accent-blue)', fontWeight: '600' }}>
                                  Match: {Math.round(src.score * 100)}%
                                </span>
                              )}
                            </div>
                            <p className="citation-snippet">
                              "{src.text_snippet}"
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Timestamp */}
                <span className="message-meta">
                  {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
              </div>
            );
          })
        )}
        
        {/* Loader/Pulsar indicator */}
        {loading && messages.length > 0 && messages[messages.length - 1].role === 'user' && (
          <div className="message-bubble assistant" style={{ padding: '12px 20px', display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div className="avatar" style={{ background: 'var(--accent-gradient)', width: '24px', height: '24px', fontSize: '10px' }}>
              <Bot size={12} />
            </div>
            <div style={{ display: 'flex', gap: '4px' }}>
              <span className="shimmer" style={{ width: '6px', height: '6px', background: 'var(--text-muted)', borderRadius: '50%', display: 'inline-block', animation: 'pulse-shimmer 1s infinite 0s' }} />
              <span className="shimmer" style={{ width: '6px', height: '6px', background: 'var(--text-muted)', borderRadius: '50%', display: 'inline-block', animation: 'pulse-shimmer 1s infinite 0.2s' }} />
              <span className="shimmer" style={{ width: '6px', height: '6px', background: 'var(--text-muted)', borderRadius: '50%', display: 'inline-block', animation: 'pulse-shimmer 1s infinite 0.4s' }} />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Error Alert Box */}
      {error && (
        <div style={{
          margin: '0 24px',
          background: 'rgba(244, 63, 94, 0.1)',
          border: '1px solid rgba(244, 63, 94, 0.25)',
          color: '#f43f5e',
          borderRadius: '8px',
          padding: '12px 16px',
          fontSize: '13px',
          display: 'flex',
          alignItems: 'center',
          gap: '10px'
        }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Input Tray */}
      <div className="chat-input-container">
        <form onSubmit={handleSend} className="chat-form">
          <textarea
            className="chat-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={activeSessionId ? "Ask anything about the indexed documents..." : "Create a new session or ask a question to initialize..."}
            disabled={loading}
          />
          <button 
            type="submit" 
            className="send-btn"
            disabled={!input.trim() || loading}
          >
            <Send size={18} />
          </button>
        </form>
      </div>
    </div>
  );
}
