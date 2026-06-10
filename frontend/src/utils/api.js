import axios from 'axios';

// Create central Axios instance pointing to the proxy prefix
const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request Interceptor: Attach JWT Token automatically from LocalStorage
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Catch 401 Unauthorized errors and wipe credentials
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      // Dispatch custom event to trigger app-level redirect to login
      window.dispatchEvent(new Event('auth-unauthorized'));
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  register: async (username, email, password) => {
    const response = await api.post('/auth/register', { username, email, password });
    return response.data;
  },
  login: async (username, password) => {
    const response = await api.post('/auth/login', { username, password });
    if (response.data && response.data.access_token) {
      localStorage.setItem('token', response.data.access_token);
    }
    return response.data;
  },
  getMe: async () => {
    const response = await api.get('/auth/me');
    localStorage.setItem('user', JSON.stringify(response.data));
    return response.data;
  },
  logout: () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  }
};

export const documentAPI = {
  upload: async (file, onUploadProgress) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress,
    });
    return response.data;
  },
  list: async () => {
    const response = await api.get('/documents');
    return response.data;
  },
  delete: async (docId) => {
    const response = await api.delete(`/documents/${docId}`);
    return response.data;
  }
};

export const chatAPI = {
  listSessions: async () => {
    const response = await api.get('/chat/sessions');
    return response.data;
  },
  createSession: async (title = 'New Conversation') => {
    const response = await api.post('/chat/sessions', { title });
    return response.data;
  },
  getSessionHistory: async (sessionId) => {
    const response = await api.get(`/chat/sessions/${sessionId}/history`);
    return response.data;
  },
  deleteSession: async (sessionId) => {
    const response = await api.delete(`/chat/sessions/${sessionId}`);
    return response.data;
  },
  ask: async (sessionId, question, topK = 4) => {
    const response = await api.post('/chat/ask', {
      session_id: sessionId,
      question,
      stream: false,
      top_k: topK
    });
    return response.data;
  }
};

export const systemAPI = {
  getHealth: async () => {
    const response = await api.get('/health');
    return response.data;
  }
};

export default api;
