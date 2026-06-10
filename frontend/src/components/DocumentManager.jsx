import React, { useState, useRef, useEffect } from 'react';
import { UploadCloud, FileText, Trash2, AlertCircle, RefreshCw, FileCode } from 'lucide-react';
import { documentAPI } from '../utils/api';

export default function DocumentManager({ onDocumentsChange }) {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);

  const fetchDocuments = async () => {
    try {
      const data = await documentAPI.list();
      setDocuments(data);
      onDocumentsChange(data.length);
    } catch (err) {
      console.error('Failed to load documents:', err);
    }
  };

  // Initial load
  useEffect(() => {
    fetchDocuments();
  }, []);

  // Poll for document statuses if any document is in 'uploaded' or 'processing' state
  useEffect(() => {
    const isProcessing = documents.some(
      (doc) => doc.status === 'uploaded' || doc.status === 'processing'
    );

    if (isProcessing) {
      const interval = setInterval(() => {
        fetchDocuments();
      }, 3000);
      return () => clearInterval(interval);
    }
  }, [documents]);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFileUpload(e.target.files[0]);
    }
  };

  const handleFileUpload = async (file) => {
    setError(null);
    setUploadingFile(file.name);
    setUploadProgress(0);
    
    // File size validations
    if (file.size > 15 * 1024 * 1024) {
      setError('File is too large. Maximum size is 15MB.');
      setUploadingFile(null);
      return;
    }

    try {
      await documentAPI.upload(file, (progressEvent) => {
        const percentCompleted = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        setUploadProgress(percentCompleted);
      });
      // Refresh documents
      await fetchDocuments();
    } catch (err) {
      console.error('Upload failed:', err);
      const detail = err.response?.data?.detail;
      setError(
        typeof detail === 'string' 
          ? detail 
          : 'Failed to upload document. Please ensure it is a valid PDF, Word, Markdown, or Text file.'
      );
    } finally {
      setUploadingFile(null);
      setUploadProgress(0);
    }
  };

  const handleDelete = async (docId) => {
    if (!window.confirm('Are you sure you want to delete this document? All associated vector embeddings will be purged.')) {
      return;
    }
    
    try {
      await documentAPI.delete(docId);
      setDocuments(documents.filter((doc) => doc.id !== docId));
      onDocumentsChange(documents.length - 1);
    } catch (err) {
      console.error('Failed to delete document:', err);
      setError('Could not delete document from vector database.');
    }
  };

  const formatBytes = (bytes, decimals = 2) => {
    if (!bytes || bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
  };

  const getFileIcon = (fileType) => {
    if (fileType === 'pdf') {
      return <FileText size={20} style={{ color: '#f43f5e' }} />;
    }
    if (fileType === 'docx') {
      return <FileText size={20} style={{ color: '#3b82f6' }} />;
    }
    if (fileType === 'md' || fileType === 'markdown') {
      return <FileCode size={20} style={{ color: '#a855f7' }} />;
    }
    return <FileText size={20} style={{ color: '#94a3b8' }} />;
  };

  return (
    <div className="tab-content">
      <div style={{ marginBottom: '24px', display: 'flex', justifyContent: 'between', alignItems: 'center' }}>
        <div>
          <h2 style={{ fontSize: '20px', fontWeight: '700', marginBottom: '4px' }}>Document Library</h2>
          <p style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
            Index documents to add them to your semantic search pool. Supported file formats: PDF, DOCX, TXT, MD.
          </p>
        </div>
        <button 
          onClick={fetchDocuments}
          style={{
            background: 'var(--bg-glass)',
            border: '1px solid var(--border-light)',
            borderRadius: '8px',
            color: 'var(--text-primary)',
            padding: '8px 12px',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            fontSize: '12px'
          }}
        >
          <RefreshCw size={12} />
          <span>Sync Status</span>
        </button>
      </div>

      {error && (
        <div style={{
          background: 'rgba(244, 63, 94, 0.1)',
          border: '1px solid rgba(244, 63, 94, 0.25)',
          color: '#f43f5e',
          borderRadius: '8px',
          padding: '12px 16px',
          fontSize: '13px',
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
          marginBottom: '20px'
        }}>
          <AlertCircle size={16} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}

      {/* Drag & Drop Area */}
      <div 
        className={`dropzone ${dragActive ? 'active' : ''}`}
        onDragEnter={handleDrag}
        onDragOver={handleDrag}
        onDragLeave={handleDrag}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          style={{ display: 'none' }}
          onChange={handleFileChange}
          accept=".pdf,.docx,.txt,.md,.markdown"
        />
        <div style={{
          background: 'rgba(56, 189, 248, 0.08)',
          borderRadius: '50%',
          padding: '16px',
          color: 'var(--accent-blue)',
          boxShadow: '0 0 15px rgba(56, 189, 248, 0.15)'
        }}>
          <UploadCloud size={32} />
        </div>
        <div>
          <p className="dropzone-text">
            Drag and drop your file here, or <span style={{ color: 'var(--accent-blue)', fontWeight: '500' }}>browse files</span>
          </p>
          <p className="dropzone-subtext">PDF, DOCX, TXT, or MD (max. 15MB)</p>
        </div>
      </div>

      {/* Uploading Status */}
      {uploadingFile && (
        <div style={{
          background: 'rgba(56, 189, 248, 0.08)',
          border: '1px solid var(--border-neon)',
          borderRadius: '10px',
          padding: '16px',
          marginBottom: '24px'
        }}>
          <div style={{ display: 'flex', justifyContent: 'between', fontSize: '13px', marginBottom: '8px' }}>
            <span style={{ fontWeight: '500' }}>Uploading {uploadingFile}...</span>
            <span>{uploadProgress}%</span>
          </div>
          <div style={{
            background: 'rgba(255,255,255,0.05)',
            borderRadius: '4px',
            height: '6px',
            overflow: 'hidden',
            position: 'relative'
          }}>
            <div style={{
              background: 'var(--accent-gradient)',
              width: `${uploadProgress}%`,
              height: '100%',
              borderRadius: '4px',
              transition: 'width 0.2s ease'
            }} />
          </div>
        </div>
      )}

      {/* Indexed Document Listings */}
      <h3 style={{ fontSize: '14px', fontWeight: '600', textTransform: 'uppercase', color: 'var(--text-muted)', letterSpacing: '0.05em', marginBottom: '12px' }}>
        Indexed Materials ({documents.length})
      </h3>

      {documents.length === 0 ? (
        <div style={{
          border: '1px dashed var(--border-light)',
          borderRadius: '10px',
          padding: '40px 20px',
          textAlign: 'center',
          color: 'var(--text-secondary)'
        }}>
          <p style={{ fontSize: '14px', marginBottom: '4px' }}>No documents in your library</p>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Upload files above to populate the vector search space.</p>
        </div>
      ) : (
        <div className="document-list">
          {documents.map((doc) => (
            <div key={doc.id} className="document-item">
              <div className="doc-info">
                {getFileIcon(doc.file_type)}
                <div style={{ minWidth: 0 }}>
                  <p className="doc-name" title={doc.filename}>{doc.filename}</p>
                  <p className="doc-size">
                    {formatBytes(doc.file_size)} • {new Date(doc.created_at).toLocaleDateString()}
                  </p>
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <span className={`status-badge ${doc.status}`}>
                  {doc.status}
                </span>

                {doc.error_message && (
                  <div 
                    title={doc.error_message}
                    style={{
                      color: 'var(--accent-red)',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center'
                    }}
                  >
                    <AlertCircle size={16} />
                  </div>
                )}

                <button
                  onClick={() => handleDelete(doc.id)}
                  style={{
                    background: 'transparent',
                    border: 'none',
                    color: 'var(--text-muted)',
                    cursor: 'pointer',
                    padding: '6px',
                    borderRadius: '6px',
                    transition: 'all 0.15s ease'
                  }}
                  onMouseOver={(e) => e.currentTarget.style.color = 'var(--accent-red)'}
                  onMouseOut={(e) => e.currentTarget.style.color = 'var(--text-muted)'}
                  title="Purge Document Chunks"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
