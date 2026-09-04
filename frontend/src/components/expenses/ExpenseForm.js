import React, { useState } from 'react';
import { Input, Select, Button, Alert } from '../ui';
import { validateExpense } from '../../utils/helpers';
import { api } from '../../utils/api';

const EXPENSE_CATEGORIES = [
  { value: 'meals', label: 'Meals & Food' },
  { value: 'transportation', label: 'Transportation' },
  { value: 'office', label: 'Office Supplies' },
  { value: 'travel', label: 'Travel' },
  { value: 'entertainment', label: 'Entertainment' },
  { value: 'other', label: 'Other' },
];

const ExpenseForm = ({ onSubmit, loading, error }) => {
  const [expense, setExpense] = useState({
    description: '',
    amount: '',
    category: ''
  });
  
  const [validationErrors, setValidationErrors] = useState({});
  const [submitted, setSubmitted] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);
  const [ocrLoading, setOcrLoading] = useState(false);
  const [ocrError, setOcrError] = useState(null);
  const [ocrResult, setOcrResult] = useState(null);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setExpense(prev => ({ ...prev, [name]: value }));
    
    if (submitted) {
      const { errors } = validateExpense({ ...expense, [name]: value });
      setValidationErrors(prev => ({ ...prev, [name]: errors[name] }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitted(true);
    
    // Client-side validation
    const validation = validateExpense(expense);
    setValidationErrors(validation.errors);
    
    if (!validation.isValid) {
      return;
    }
    
    // Submit form
    const success = await onSubmit({
      description: expense.description,
      amount: parseFloat(expense.amount),
      category: expense.category,
      receipt_url: ocrResult?.receipt_url || null,
      ocr_data: ocrResult || null
    });
    
    if (success) {
      setExpense({ description: '', amount: '', category: '' });
      setOcrResult(null);
      setSubmitSuccess(true);
      setValidationErrors({});
      setTimeout(() => setSubmitSuccess(false), 3000);
    }
  };

  const handleReceiptUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setOcrLoading(true);
    setOcrError(null);
    setOcrResult(null);
    try {
      const { task_id, receipt_url } = await api.uploadReceipt(file);
      // Poll for result
      let attempts = 0;
      let result = null;
      while (attempts < 20) { // ~20s max
        await new Promise(res => setTimeout(res, 1000));
        result = await api.getReceiptResult(task_id);
        if (result.status === 'done') break;
        if (result.status === 'error') throw new Error(result.error || 'OCR failed');
        attempts++;
      }
      if (result.status !== 'done') throw new Error('Timed out waiting for OCR result');
      
      const ocrData = {
        ...result.data,
        receipt_url: receipt_url || result.data?.receipt_url
      };
      setOcrResult(ocrData);

      // Prefill form fields
      setExpense(prev => ({
        ...prev,
        description: ocrData.merchant && ocrData.merchant !== 'Unknown Merchant' ? ocrData.merchant : prev.description || 'Receipt Expense',
        amount: ocrData.total ? String(ocrData.total) : prev.amount
      }));
    } catch (err) {
      setOcrError(err.message || 'Failed to process receipt');
    } finally {
      setOcrLoading(false);
    }
  };

  return (
    <div className="bg-white shadow-sm rounded-lg p-6">
      <h2 className="text-lg font-medium text-gray-900 mb-4">Add New Expense</h2>
      
      {error && <Alert variant="error" className="mb-4">{error}</Alert>}
      {submitSuccess && <Alert variant="success" className="mb-4">Expense added successfully!</Alert>}

      {/* Receipt OCR Upload Section (Top for convenience) */}
      <div className="mb-5 p-3.5 bg-blue-50/60 rounded-lg border border-blue-100">
        <label className="block text-xs font-semibold uppercase tracking-wider text-blue-800 mb-1.5">
          📷 Smart Scan (Upload Receipt Image)
        </label>
        <p className="text-xs text-blue-600 mb-2">Upload a receipt or invoice image to auto-fill the form using OCR.</p>
        <input 
          type="file" 
          accept="image/*" 
          onChange={handleReceiptUpload} 
          disabled={ocrLoading || loading}
          className="text-xs text-gray-600 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-blue-600 file:text-white hover:file:bg-blue-700 cursor-pointer"
        />
        {ocrLoading && (
          <div className="flex items-center space-x-2 text-blue-700 text-xs font-medium mt-2">
            <span className="inline-block animate-spin">⏳</span>
            <span>Scanning receipt & extracting totals...</span>
          </div>
        )}
        {ocrError && <Alert variant="error" className="mt-2 text-xs">{ocrError}</Alert>}
        
        {ocrResult && (
          <div className="mt-3 text-xs bg-white p-3 rounded-md border border-blue-200">
            <div className="font-semibold text-green-700 mb-1">✓ Receipt Scanned Successfully:</div>
            <div className="grid grid-cols-2 gap-1 text-gray-700">
              <div><b>Merchant:</b> {ocrResult.merchant || 'N/A'}</div>
              <div><b>Total:</b> {ocrResult.total ? `$${ocrResult.total}` : 'N/A'}</div>
              {ocrResult.date && <div><b>Date:</b> {ocrResult.date}</div>}
            </div>
            {ocrResult.items && ocrResult.items.length > 0 && (
              <div className="mt-2 pt-2 border-t border-gray-100">
                <span className="text-gray-500 font-medium">Items found:</span>
                <ul className="list-disc list-inside text-gray-600 mt-1">
                  {ocrResult.items.slice(0, 3).map((item, i) => (
                    <li key={i}>{typeof item === 'object' ? `${item.name} (${item.price})` : item}</li>
                  ))}
                  {ocrResult.items.length > 3 && <li>+{ocrResult.items.length - 3} more items</li>}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
      
      <form onSubmit={handleSubmit}>
        <Input
          label="Description"
          id="description"
          name="description"
          value={expense.description}
          onChange={handleChange}
          placeholder="Business lunch, office supplies, etc."
          error={validationErrors.description}
          required
        />
        
        <Input
          label="Amount ($)"
          id="amount"
          name="amount"
          type="number"
          step="0.01"
          min="0.01"
          value={expense.amount}
          onChange={handleChange}
          placeholder="0.00"
          error={validationErrors.amount}
          required
        />
        
        <Select
          label="Category"
          id="category"
          name="category"
          value={expense.category}
          onChange={handleChange}
          options={[{ value: '', label: 'Select a category' }, ...EXPENSE_CATEGORIES]}
          error={validationErrors.category}
          required
        />
        
        <Button
          type="submit"
          className="w-full mt-4"
          disabled={loading || ocrLoading}
        >
          {loading ? 'Adding...' : 'Add Expense'}
        </Button>
      </form>
    </div>
  );
};

export default ExpenseForm;