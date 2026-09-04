import React, { useState } from 'react';
import { Badge, Button, Card, Spinner } from '../ui';
import { formatCurrency, formatDate, getCategoryIcon } from '../../utils/helpers';
import { Check, X, Search, RefreshCw, Trash2, Edit2, Download, FileText } from 'lucide-react';

import { api, API_BASE } from '../../utils/api';

const EXPENSE_CATEGORIES = [
  { value: 'meals', label: 'Meals & Food' },
  { value: 'transportation', label: 'Transportation' },
  { value: 'office', label: 'Office Supplies' },
  { value: 'travel', label: 'Travel' },
  { value: 'entertainment', label: 'Entertainment' },
  { value: 'other', label: 'Other' },
];

const ExpenseList = ({ 
  expenses, 
  onUpdateStatus, 
  onUpdateExpense, 
  onDeleteExpense, 
  onRefresh, 
  loading, 
  error 
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [sortBy, setSortBy] = useState('date');
  const [sortDirection, setSortDirection] = useState('desc');

  // Edit Modal State
  const [editingExpense, setEditingExpense] = useState(null);
  const [editForm, setEditForm] = useState({ description: '', amount: '', category: '' });
  const [editLoading, setEditLoading] = useState(false);

  // Receipt Modal State
  const [receiptModalExpense, setReceiptModalExpense] = useState(null);

  // Get unique categories from expenses
  const categories = [...new Set(expenses.map(expense => expense.category))];
  
  // Filter and sort expenses
  const filteredExpenses = expenses.filter(expense => {
    const matchesSearch = searchTerm === '' || 
      (expense.description && expense.description.toLowerCase().includes(searchTerm.toLowerCase()));
    
    const matchesCategory = filterCategory === '' || expense.category === filterCategory;
    
    const matchesStatus = filterStatus === '' || expense.status === filterStatus;
    
    return matchesSearch && matchesCategory && matchesStatus;
  });
  
  // Sort expenses
  const sortedExpenses = [...filteredExpenses].sort((a, b) => {
    let comparison = 0;
    
    if (sortBy === 'date') {
      comparison = new Date(a.created_at) - new Date(b.created_at);
    } else if (sortBy === 'amount') {
      comparison = a.amount - b.amount;
    } else if (sortBy === 'description') {
      comparison = (a.description || '').localeCompare(b.description || '');
    } else if (sortBy === 'category') {
      comparison = (a.category || '').localeCompare(b.category || '');
    }
    
    return sortDirection === 'asc' ? comparison : -comparison;
  });

  const handleApprove = (expenseId) => {
    onUpdateStatus(expenseId, 'PAID');
  };
  
  const handleReject = (expenseId) => {
    onUpdateStatus(expenseId, 'REJECTED');
  };

  const handleDelete = async (expenseId) => {
    if (window.confirm('Are you sure you want to delete this expense?')) {
      if (onDeleteExpense) {
        await onDeleteExpense(expenseId);
      }
    }
  };

  const handleOpenEdit = (expense) => {
    setEditingExpense(expense);
    setEditForm({
      description: expense.description || '',
      amount: expense.amount || '',
      category: expense.category || 'other'
    });
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!editingExpense || !onUpdateExpense) return;
    setEditLoading(true);
    try {
      await onUpdateExpense(editingExpense.id, {
        description: editForm.description,
        amount: parseFloat(editForm.amount),
        category: editForm.category
      });
      setEditingExpense(null);
    } finally {
      setEditLoading(false);
    }
  };

  const handleExportCsv = () => {
    window.open(api.getExportCsvUrl(), '_blank');
  };
  
  return (
    <div className="bg-white shadow-sm rounded-lg p-6">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-6">
        <h2 className="text-lg font-medium text-gray-900">Expenses</h2>
        
        <div className="flex items-center space-x-2">
          <Button onClick={handleExportCsv} variant="secondary" size="sm" title="Export to CSV">
            <Download size={15} className="mr-1" />
            Export CSV
          </Button>

          <Button onClick={onRefresh} variant="secondary" size="sm" disabled={loading} title="Refresh list">
            <RefreshCw size={15} className={`mr-1 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        </div>
      </div>
      
      {/* Search and filters */}
      <div className="mb-6 space-y-4">
        <div className="relative">
          <div className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none">
            <Search size={18} className="text-gray-400" />
          </div>
          <input
            type="text"
            className="bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-blue-500 focus:border-blue-500 block w-full pl-10 p-2.5"
            placeholder="Search expenses by description..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
        
        <div className="flex flex-wrap gap-2">
          {/* Category filter */}
          <select
            className="bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-blue-500 focus:border-blue-500 p-2.5"
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value)}
          >
            <option value="">All Categories</option>
            {categories.map(category => (
              <option key={category} value={category}>{category}</option>
            ))}
          </select>
          
          {/* Status filter */}
          <select
            className="bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-blue-500 focus:border-blue-500 p-2.5"
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
          >
            <option value="">All Statuses</option>
            <option value="PENDING">Pending</option>
            <option value="PAID">Paid</option>
            <option value="REIMBURSED">Reimbursed</option>
            <option value="REJECTED">Rejected</option>
          </select>
          
          {/* Sort options */}
          <select
            className="bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-lg focus:ring-blue-500 focus:border-blue-500 p-2.5"
            value={`${sortBy}-${sortDirection}`}
            onChange={(e) => {
              const [field, direction] = e.target.value.split('-');
              setSortBy(field);
              setSortDirection(direction);
            }}
          >
            <option value="date-desc">Latest First</option>
            <option value="date-asc">Oldest First</option>
            <option value="amount-desc">Highest Amount</option>
            <option value="amount-asc">Lowest Amount</option>
            <option value="description-asc">Description (A-Z)</option>
            <option value="category-asc">Category (A-Z)</option>
          </select>
        </div>
      </div>
      
      {/* Loading state */}
      {loading && (
        <div className="flex justify-center items-center py-8">
          <Spinner size="lg" className="border-blue-500" />
          <span className="ml-2 text-gray-600">Loading expenses...</span>
        </div>
      )}
      
      {/* Error state */}
      {error && (
        <div className="bg-red-50 text-red-800 p-4 rounded-lg mb-4">
          {error}
        </div>
      )}

      {/* Empty state */}
      {!loading && sortedExpenses.length === 0 && (
        <Card className="text-center py-12">
          <h3 className="text-lg font-medium text-gray-900 mb-2">No expenses found</h3>
          <p className="text-gray-600 mb-4">
            {expenses.length > 0
              ? 'Try changing your filters or search term'
              : 'Add your first expense or upload a receipt to get started!'}
          </p>
          <Button onClick={onRefresh} variant="secondary">
            <RefreshCw size={16} className="mr-2" />
            Refresh
          </Button>
        </Card>
      )}
      
      {/* Expenses list */}
      {!loading && (
        <div className="space-y-3">
          {sortedExpenses.map(expense => (
            <div key={expense.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-sm hover:border-gray-300 transition bg-white">
              <div className="flex justify-between items-start flex-wrap gap-2">
                <div className="flex items-start space-x-3">
                  <div className="bg-blue-50 text-blue-600 p-2.5 rounded-lg">
                    <span className="text-xl">{getCategoryIcon(expense.category)}</span>
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">{expense.description}</h3>
                    <p className="text-sm text-gray-600">
                      <span className="font-medium text-gray-900">{formatCurrency(expense.amount)}</span> • <span className="capitalize">{expense.category}</span>
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      {formatDate(expense.created_at)}
                    </p>
                  </div>
                </div>
                
                <div className="flex flex-col items-end space-y-2">
                  <div className="flex items-center space-x-2">
                    <Badge 
                      variant={
                        expense.status === 'PAID' || expense.status === 'REIMBURSED' 
                          ? 'success' 
                          : expense.status === 'REJECTED' 
                          ? 'danger' 
                          : 'warning'
                      }
                    >
                      {expense.status}
                    </Badge>
                  </div>

                  <div className="flex items-center space-x-1 mt-2">
                    {/* View Receipt / OCR Modal Button */}
                    {(expense.receipt_url || expense.ocr_data) && (
                      <button
                        onClick={() => setReceiptModalExpense(expense)}
                        className="p-1.5 text-gray-500 hover:text-blue-600 hover:bg-blue-50 rounded"
                        title="View Receipt & OCR Details"
                      >
                        <FileText size={16} />
                      </button>
                    )}

                    {/* Approve / Reject Actions for Pending */}
                    {expense.status === 'PENDING' && (
                      <>
                        <Button
                          onClick={() => handleApprove(expense.id)}
                          variant="success"
                          size="xs"
                          title="Mark as Paid"
                        >
                          <Check size={14} />
                        </Button>
                        <Button
                          onClick={() => handleReject(expense.id)}
                          variant="danger"
                          size="xs"
                          title="Reject"
                        >
                          <X size={14} />
                        </Button>
                      </>
                    )}

                    {/* Edit Button */}
                    <button
                      onClick={() => handleOpenEdit(expense)}
                      className="p-1.5 text-gray-500 hover:text-amber-600 hover:bg-amber-50 rounded"
                      title="Edit Expense"
                    >
                      <Edit2 size={15} />
                    </button>

                    {/* Delete Button */}
                    <button
                      onClick={() => handleDelete(expense.id)}
                      className="p-1.5 text-gray-500 hover:text-red-600 hover:bg-red-50 rounded"
                      title="Delete Expense"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
      
      {/* Results summary */}
      {!loading && sortedExpenses.length > 0 && (
        <div className="mt-4 text-sm text-gray-500 text-right">
          Showing {sortedExpenses.length} of {expenses.length} expenses
        </div>
      )}

      {/* Edit Modal */}
      {editingExpense && (
        <div className="fixed inset-0 bg-black bg-opacity-40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-bold text-gray-900">Edit Expense</h3>
              <button 
                onClick={() => setEditingExpense(null)} 
                className="text-gray-400 hover:text-gray-600"
              >
                <X size={20} />
              </button>
            </div>
            
            <form onSubmit={handleSaveEdit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <input
                  type="text"
                  required
                  value={editForm.description}
                  onChange={(e) => setEditForm(prev => ({ ...prev, description: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500 text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Amount ($)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  min="0.01"
                  value={editForm.amount}
                  onChange={(e) => setEditForm(prev => ({ ...prev, amount: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500 text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
                <select
                  value={editForm.category}
                  onChange={(e) => setEditForm(prev => ({ ...prev, category: e.target.value }))}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-blue-500 focus:border-blue-500 text-sm bg-white"
                >
                  {EXPENSE_CATEGORIES.map(cat => (
                    <option key={cat.value} value={cat.value}>{cat.label}</option>
                  ))}
                </select>
              </div>

              <div className="flex justify-end space-x-2 pt-3 border-t">
                <Button 
                  type="button" 
                  variant="secondary" 
                  onClick={() => setEditingExpense(null)}
                  disabled={editLoading}
                >
                  Cancel
                </Button>
                <Button 
                  type="submit" 
                  variant="primary"
                  disabled={editLoading}
                >
                  {editLoading ? 'Saving...' : 'Save Changes'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Receipt Preview & OCR Details Modal */}
      {receiptModalExpense && (
        <div className="fixed inset-0 bg-black bg-opacity-50 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center mb-4 pb-3 border-b">
              <div>
                <h3 className="text-lg font-bold text-gray-900">Receipt Details</h3>
                <p className="text-xs text-gray-500">{receiptModalExpense.description} • {formatCurrency(receiptModalExpense.amount)}</p>
              </div>
              <button 
                onClick={() => setReceiptModalExpense(null)} 
                className="text-gray-400 hover:text-gray-600"
              >
                <X size={20} />
              </button>
            </div>

            <div className="space-y-4">
              {receiptModalExpense.receipt_url && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-700 mb-2">Receipt Image:</h4>
                  <div className="border border-gray-200 rounded-lg p-2 bg-gray-50 flex justify-center">
                    <img 
                      src={receiptModalExpense.receipt_url.startsWith('http') ? receiptModalExpense.receipt_url : `${API_BASE}${receiptModalExpense.receipt_url}`}
                      alt="Receipt"
                      className="max-h-72 object-contain rounded"
                      onError={(e) => {
                        e.target.onerror = null;
                        e.target.style.display = 'none';
                        e.target.parentNode.innerHTML = '<span class="text-sm text-gray-400 p-4">Image preview unavailable</span>';
                      }}
                    />
                  </div>
                </div>
              )}

              {receiptModalExpense.ocr_data && (
                <div className="border border-gray-200 rounded-lg p-4 bg-gray-50">
                  <h4 className="text-sm font-semibold text-gray-700 mb-2">Extracted OCR Information:</h4>
                  <div className="grid grid-cols-2 gap-2 text-sm mb-3">
                    <div><span className="text-gray-500">Merchant:</span> <span className="font-medium">{receiptModalExpense.ocr_data.merchant || 'N/A'}</span></div>
                    <div><span className="text-gray-500">Date:</span> <span className="font-medium">{receiptModalExpense.ocr_data.date || 'N/A'}</span></div>
                    <div><span className="text-gray-500">Extracted Total:</span> <span className="font-medium">${receiptModalExpense.ocr_data.total || 'N/A'}</span></div>
                  </div>

                  {receiptModalExpense.ocr_data.items && receiptModalExpense.ocr_data.items.length > 0 && (
                    <div className="mt-3">
                      <p className="text-xs font-semibold text-gray-600 mb-1">Line Items:</p>
                      <ul className="text-xs space-y-1 bg-white p-2 rounded border border-gray-200">
                        {receiptModalExpense.ocr_data.items.map((item, idx) => (
                          <li key={idx} className="flex justify-between">
                            <span>{item.name} {item.quantity > 1 ? `(${item.quantity}x)` : ''}</span>
                            <span className="font-medium">{item.price}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {receiptModalExpense.ocr_data.ocr_text && (
                    <details className="mt-3">
                      <summary className="text-xs text-blue-600 cursor-pointer">View Raw OCR Text</summary>
                      <pre className="mt-2 p-2 bg-gray-100 rounded text-xs overflow-x-auto text-gray-700 whitespace-pre-wrap">
                        {receiptModalExpense.ocr_data.ocr_text}
                      </pre>
                    </details>
                  )}
                </div>
              )}
            </div>

            <div className="mt-6 flex justify-end">
              <Button variant="secondary" onClick={() => setReceiptModalExpense(null)}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ExpenseList;