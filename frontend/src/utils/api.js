/**
 * API utility functions for expense tracker
 */

export const API_BASE = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
    this.name = 'ApiError';
  }
}

export const api = {
  // Authentication
  async login(username, password) {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    
    const response = await fetch(`${API_BASE}/token`, {
      method: 'POST',
      body: formData
    });
    
    if (!response.ok) {
      throw new ApiError('Login failed', response.status);
    }
    
    return response.json();
  },

  // Expenses
  async getExpenses(token, filters = {}) {
    const params = new URLSearchParams();
    if (filters.category) params.append('category', filters.category);
    if (filters.status) params.append('status', filters.status);
    if (filters.search) params.append('search', filters.search);
    
    const queryString = params.toString() ? `?${params.toString()}` : '';
    const response = await fetch(`${API_BASE}/expenses/${queryString}`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });
    
    if (!response.ok) {
      throw new ApiError('Failed to fetch expenses', response.status);
    }
    
    return response.json();
  },

  async createExpense(token, expense) {
    const response = await fetch(`${API_BASE}/expenses/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(expense)
    });
    
    if (!response.ok) {
      throw new ApiError('Failed to create expense', response.status);
    }
    
    return response.json();
  },

  async updateExpense(token, expenseId, expenseData) {
    const response = await fetch(`${API_BASE}/expenses/${expenseId}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(expenseData)
    });

    if (!response.ok) {
      throw new ApiError('Failed to update expense', response.status);
    }

    return response.json();
  },

  async updateExpenseStatus(token, expenseId, status) {
    const response = await fetch(`${API_BASE}/expenses/${expenseId}/status`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ status })
    });
    
    if (!response.ok) {
      throw new ApiError('Failed to update expense status', response.status);
    }
    
    return response.json();
  },

  async deleteExpense(token, expenseId) {
    const response = await fetch(`${API_BASE}/expenses/${expenseId}`, {
      method: 'DELETE',
      headers: {
        'Authorization': `Bearer ${token}`
      }
    });

    if (!response.ok) {
      throw new ApiError('Failed to delete expense', response.status);
    }

    return response.json();
  },

  // Export CSV
  getExportCsvUrl() {
    return `${API_BASE}/expenses-export/csv`;
  },

  // Chat
  async chatWithExpenses(token, question) {
    const response = await fetch(`${API_BASE}/chat/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ question })
    });
    
    if (!response.ok) {
      throw new ApiError('Failed to get chat response', response.status);
    }
    
    return response.json();
  },

  // Receipt OCR
  async uploadReceipt(file) {
    const formData = new FormData();
    formData.append('file', file);
    const response = await fetch(`${API_BASE}/upload-receipt/`, {
      method: 'POST',
      body: formData
    });
    if (!response.ok) {
      throw new ApiError('Failed to upload receipt', response.status);
    }
    return response.json();
  },

  async getReceiptResult(taskId) {
    const response = await fetch(`${API_BASE}/receipt-result/${taskId}`);
    if (!response.ok) {
      throw new ApiError('Failed to fetch receipt result', response.status);
    }
    return response.json();
  }
};

export { ApiError };

