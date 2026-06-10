import React, { useState, useEffect } from 'react';
import AuthCard from './components/AuthCard';
import Sidebar from './components/Sidebar';
import ChatWindow from './components/ChatWindow';
import DocumentManager from './components/DocumentManager';
import { authAPI, chatAPI, documentAPI } from './utils/api';

export default function App() {
  const [user, setUser] = useState(null);
  const [tokenChecked, setTokenChecked] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [activeTab, setActiveTab] = useState('chat'); // 'chat' or 'documents'
  const [documentCount, setDocumentCount] = useState(0);

  // Check login state on mount
  useEffect(() => {
    const checkAuth = async () => {
      const token = localStorage.getItem('token');
      if (token) {
        try {
          const userData = await authAPI.getMe();
          setUser(userData);
          // Pre-fetch sessions and doc count
          loadSessions();
          loadDocumentCount();
        } catch (err) {
          console.error('Session validation failed on startup:', err);
          handleLogout();
        }
      }
      setTokenChecked(true);
    };

    checkAuth();

    // Listen for 401 Unauthorized API responses
    const handleUnauthorized = () => {
      handleLogout();
    };
    window.addEventListener('auth-unauthorized', handleUnauthorized);
    return () => window.removeEventListener('auth-unauthorized', handleUnauthorized);
  }, []);

  const loadSessions = async () => {
    try {
      const data = await chatAPI.listSessions();
      setSessions(data);
      if (data.length > 0 && !activeSessionId) {
        setActiveSessionId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load sessions:', err);
    }
  };

  const loadDocumentCount = async () => {
    try {
      const docs = await documentAPI.list();
      setDocumentCount(docs.length);
    } catch (err) {
      console.error('Failed to fetch document count:', err);
    }
  };

  const handleAuthSuccess = (userData) => {
    setUser(userData);
    loadSessions();
    loadDocumentCount();
  };

  const handleLogout = () => {
    authAPI.logout();
    setUser(null);
    setSessions([]);
    setActiveSessionId(null);
    setDocumentCount(0);
    setActiveTab('chat');
  };

  const handleSessionSelect = (sessionId) => {
    setActiveSessionId(sessionId);
    setActiveTab('chat');
  };

  const handleSessionCreated = (newSession) => {
    setSessions(prev => [newSession, ...prev]);
    setActiveSessionId(newSession.id);
    setActiveTab('chat');
  };

  const handleSessionDeleted = (deletedId) => {
    setSessions(prev => prev.filter(s => s.id !== deletedId));
    if (activeSessionId === deletedId) {
      const remaining = sessions.filter(s => s.id !== deletedId);
      setActiveSessionId(remaining.length > 0 ? remaining[0].id : null);
    }
  };

  const handleSessionTitleUpdate = (sessionId, title) => {
    // Re-fetch sessions to sync title list or update locally
    setSessions(prev => prev.map(s => {
      if (s.id === sessionId) {
        return { ...s, title };
      }
      return s;
    }));
    setActiveSessionId(sessionId);
  };

  if (!tokenChecked) {
    return (
      <div className="auth-wrapper" style={{ fontSize: '18px', fontWeight: '500', color: 'var(--text-secondary)' }}>
        <div className="shimmer">Loading Workspace...</div>
      </div>
    );
  }

  if (!user) {
    return <AuthCard onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <Sidebar
        user={user}
        sessions={sessions}
        activeSessionId={activeSessionId}
        onSessionSelect={handleSessionSelect}
        onSessionCreated={handleSessionCreated}
        onSessionDeleted={handleSessionDeleted}
        onLogout={handleLogout}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        documentCount={documentCount}
      />

      {/* Main Panel Viewport */}
      <main className="main-content">
        {activeTab === 'chat' ? (
          <ChatWindow
            activeSessionId={activeSessionId}
            onSessionTitleUpdate={handleSessionTitleUpdate}
          />
        ) : (
          <DocumentManager 
            onDocumentsChange={(count) => setDocumentCount(count)}
          />
        )}
      </main>
    </div>
  );
}
