import React from 'react';
import { Plus, MessageSquare, Trash2, LogOut, FileText, Database } from 'lucide-react';
import { chatAPI } from '../utils/api';

export default function Sidebar({
  user,
  sessions,
  activeSessionId,
  onSessionSelect,
  onSessionCreated,
  onSessionDeleted,
  onLogout,
  activeTab,
  onTabChange,
  documentCount
}) {
  
  const handleNewChat = async () => {
    try {
      const session = await chatAPI.createSession();
      onSessionCreated(session);
    } catch (err) {
      console.error('Failed to create new chat session:', err);
    }
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation(); // Avoid selecting the deleted item
    try {
      await chatAPI.deleteSession(sessionId);
      onSessionDeleted(sessionId);
    } catch (err) {
      console.error('Failed to delete session:', err);
    }
  };

  const getInitials = (name) => {
    if (!name) return 'U';
    return name.charAt(0).toUpperCase();
  };

  return (
    <aside className="sidebar">
      {/* Header */}
      <div className="sidebar-header">
        <div className="logo-container">
          <div style={{
            width: '32px',
            height: '32px',
            background: 'var(--accent-gradient)',
            borderRadius: '8px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white',
            fontWeight: 'bold',
            fontSize: '18px'
          }}>
            R
          </div>
          <span className="logo-text">Enterprise RAG</span>
        </div>
      </div>

      {/* Primary Action */}
      <button className="new-chat-btn" onClick={handleNewChat}>
        <Plus size={16} />
        <span>New Chat Session</span>
      </button>

      {/* Navigation Tabs (Chat vs Documents) */}
      <div style={{ padding: '0 12px 10px', display: 'flex', gap: '6px' }}>
        <button
          onClick={() => onTabChange('chat')}
          style={{
            flex: 1,
            background: activeTab === 'chat' ? 'rgba(56, 189, 248, 0.08)' : 'transparent',
            border: activeTab === 'chat' ? '1px solid rgba(56, 189, 248, 0.2)' : '1px solid transparent',
            borderRadius: '8px',
            color: activeTab === 'chat' ? 'var(--accent-blue)' : 'var(--text-secondary)',
            padding: '8px',
            fontSize: '12px',
            fontWeight: '500',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px',
            transition: 'all 0.15s ease'
          }}
        >
          <MessageSquare size={14} />
          <span>Chat</span>
        </button>
        <button
          onClick={() => onTabChange('documents')}
          style={{
            flex: 1,
            background: activeTab === 'documents' ? 'rgba(56, 189, 248, 0.08)' : 'transparent',
            border: activeTab === 'documents' ? '1px solid rgba(56, 189, 248, 0.2)' : '1px solid transparent',
            borderRadius: '8px',
            color: activeTab === 'documents' ? 'var(--accent-blue)' : 'var(--text-secondary)',
            padding: '8px',
            fontSize: '12px',
            fontWeight: '500',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px',
            transition: 'all 0.15s ease'
          }}
        >
          <FileText size={14} />
          <span>Documents ({documentCount})</span>
        </button>
      </div>

      <div className="sidebar-menu-title">
        {activeTab === 'chat' ? 'Conversations' : 'Intelligence Pool'}
      </div>

      {/* Scrollable list */}
      <div className="sidebar-scrollable">
        {activeTab === 'chat' ? (
          sessions.length === 0 ? (
            <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: '12px', marginTop: '30px' }}>
              No chats yet. Click "New Chat" to begin.
            </div>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                className={`session-item ${activeSessionId === s.id ? 'active' : ''}`}
                onClick={() => onSessionSelect(s.id)}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0, flex: 1 }}>
                  <MessageSquare size={14} style={{ flexShrink: 0, opacity: 0.7 }} />
                  <span className="session-title">{s.title}</span>
                </div>
                <button
                  className="delete-btn-icon"
                  onClick={(e) => handleDeleteSession(e, s.id)}
                  title="Delete Session"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))
          )
        ) : (
          <div style={{ 
            background: 'rgba(255,255,255,0.02)', 
            border: '1px solid var(--border-light)',
            borderRadius: '10px',
            padding: '16px',
            fontSize: '12px',
            color: 'var(--text-secondary)'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px', color: 'var(--accent-blue)' }}>
              <Database size={14} />
              <span style={{ fontWeight: '600' }}>Vector Database</span>
            </div>
            <p style={{ lineHeight: '1.4', marginBottom: '8px' }}>
              Upload source materials in the Document tab. Chunks are automatically embedded and saved in Chroma DB.
            </p>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
              Chroma Persist Path:<br/>
              <code style={{ background: 'black', padding: '2px 4px', borderRadius: '4px', display: 'block', marginTop: '4px' }}>
                ./chroma_db
              </code>
            </div>
          </div>
        )}
      </div>

      {/* Profile and Logout Footer */}
      {user && (
        <div className="sidebar-footer">
          <div className="user-profile">
            <div className="avatar">
              {getInitials(user.username)}
            </div>
            <span className="username-display" title={user.email}>
              {user.username}
            </span>
          </div>
          <button className="logout-btn" onClick={onLogout} title="Log Out">
            <LogOut size={16} />
          </button>
        </div>
      )}
    </aside>
  );
}
