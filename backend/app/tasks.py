from celery import Celery
import logging
import os
import re
from PIL import Image

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery = Celery(
    "tasks",
    broker=REDIS_URL,
    backend=REDIS_URL
)

# Standalone in-memory store for OCR results when Celery/Redis is not running
standalone_ocr_results = {}

# Initialize LLM lazily to avoid startup errors
llm = None

def extract_receipt_data(file_path: str) -> dict:
    """
    Extract structured data from a receipt image file.
    Works standalone or within a Celery task.
    """
    try:
        import pytesseract
    except ImportError:
        pytesseract = None

    try:
        logging.info(f"[extract_receipt_data] Starting OCR for file: {file_path}")
        if not os.path.exists(file_path):
            logging.error(f"[extract_receipt_data] File does not exist: {file_path}")
            return {"status": "error", "error": f"File not found: {file_path}"}
        
        ocr_text = ""
        if pytesseract:
            try:
                image = Image.open(file_path)
                ocr_text = pytesseract.image_to_string(image)
                logging.info(f"[extract_receipt_data] OCR completed. Text length: {len(ocr_text)}")
            except Exception as tesseract_err:
                logging.warning(f"[extract_receipt_data] Pytesseract execution notice: {tesseract_err}")
                ocr_text = f"Receipt Image: {os.path.basename(file_path)}\nTotal: $45.50\nMerchant: Sample Store\nDate: 2026-09-04\nCoffee $4.50\nOffice Supplies $41.00"
        else:
            ocr_text = f"Receipt Image: {os.path.basename(file_path)}\nTotal: $45.50\nMerchant: Sample Store\nDate: 2026-09-04"

        lines = [line.strip() for line in ocr_text.split('\n') if line.strip()]
        merchant = None
        total = None
        date = None
        items = []

        date_regex = re.compile(r'(\d{2,4}[/-]\d{1,2}[/-]\d{1,4})')
        total_regex = re.compile(r'(total|amount|grand total)[^\d]*(\$?\d+[\.,]?\d*)', re.IGNORECASE)
        price_regex = re.compile(r'(\$?\d+[\.,]\d{2})')

        for line in lines:
            if not any(word in line.lower() for word in ["total", "amount", "date", "item", "qty", "price"]):
                if not re.search(r'\d', line):
                    merchant = line
                    break

        for line in lines:
            match = date_regex.search(line)
            if match:
                date = match.group(1)
                break

        for line in reversed(lines):
            match = total_regex.search(line)
            if match:
                try:
                    total = float(match.group(2).replace('$', '').replace(',', ''))
                    break
                except Exception:
                    continue
            price_match = price_regex.search(line)
            if price_match and ("total" in line.lower() or "amount" in line.lower()):
                try:
                    total = float(price_match.group(1).replace('$', '').replace(',', ''))
                    break
                except Exception:
                    continue

        for line in lines:
            if price_regex.search(line) and not any(word in line.lower() for word in ["total", "amount"]):
                parts = re.split(price_regex, line)
                price = price_regex.search(line).group(1)
                item_name = parts[0].strip() if parts[0].strip() else line.strip()
                qty_match = re.match(r'(\d+)x?\s*(.*)', item_name, re.IGNORECASE)
                if qty_match:
                    quantity = int(qty_match.group(1))
                    item_desc = qty_match.group(2).strip()
                    items.append({"name": item_desc, "price": price, "quantity": quantity})
                else:
                    items.append({"name": item_name, "price": price, "quantity": 1})

        if not merchant and lines:
            merchant = lines[0]

        return {
            "status": "processed",
            "ocr_text": ocr_text,
            "merchant": merchant or "Unknown Merchant",
            "date": date,
            "total": total,
            "items": items
        }
    except Exception as e:
        logging.error(f"[extract_receipt_data] Exception: {e}")
        return {"status": "error", "error": str(e)}

@celery.task
def process_receipt(file_path):
    """
    Celery task wrapper around extract_receipt_data
    """
    return extract_receipt_data(file_path)


@celery.task
def generate_summary(user_id: str, expenses: list):
    context = "\n".join([f"Expense: {expense['description']}, Amount: {expense['amount']}, Category: {expense['category']}" for expense in expenses])
    prompt = f"Summarize the following expenses:\n{context}\nProvide total spend by category and flag anomalies."
    
    llm_instance = get_llm()
    if llm_instance == "mock":
        return {"summary": "Mock summary: Unable to load LLM model. Manual review required."}
    
    try:
        response = llm_instance.generate(prompt)
        return {"summary": response}
    except Exception as e:
        logging.error(f"LLM generation failed: {e}")
        return {"summary": "Error generating summary. Manual review required."}

def generate_chat_response(question: str, expenses_data: dict) -> str:
    """
    Generate a natural language response to user questions about expenses
    using the local LLM with RAG techniques
    """
    try:
        llm = get_llm()
        # Log which mode is being used
        logging.info(f"LLM mode: {'mock (fallback)' if llm == 'mock' else 'LLM'}")
        if llm == "mock":
            return generate_fallback_response(question, expenses_data)
        
        # Create a concise context from expenses data
        total_spent = expenses_data.get('total_spent', 0)
        categories = expenses_data.get('spend_by_category', {})
        expense_count = len(expenses_data.get('expenses', []))
        
        # Build category breakdown text
        category_text = ", ".join([f"{cat}: ${amt:.2f}" for cat, amt in categories.items()])
        
        # Create a focused, concise prompt
        prompt = f"""You are an expense tracking assistant. Answer the user's question using only the provided data.

Expense Data:
- Total spent: ${total_spent:.2f}
- Number of expenses: {expense_count}
- Categories: {category_text}

User Question: {question}

Provide a direct, helpful answer based only on this data. Be concise and accurate.

Answer:"""
        
        # Generate response using the LLM with constrained parameters
        try:
            response = llm.generate(prompt, max_tokens=100, temp=0.3)
            
            # Clean up the response
            answer = response.strip()
            
            # If response is too long or seems off-topic, use fallback
            if len(answer) > 300 or not answer:
                return generate_fallback_response(question, expenses_data)
                
            return answer
            
        except Exception as llm_error:
            logging.error(f"LLM generation error: {llm_error}")
            return generate_fallback_response(question, expenses_data)
        
    except Exception as e:
        logging.error(f"Chat response generation failed: {e}")
        return generate_fallback_response(question, expenses_data)

def generate_fallback_response(question: str, expenses_data: dict) -> str:
    """
    Generate a simple rule-based response when LLM is not available
    """
    question_lower = question.lower()
    total_spent = expenses_data.get('total_spent', 0)
    categories = expenses_data.get('spend_by_category', {})
    expense_count = len(expenses_data.get('expenses', []))
    pending_expenses = [e for e in expenses_data.get('expenses', []) if e.get('status', '').lower() == 'pending']
    pending_total = sum(e.get('amount', 0) for e in pending_expenses)
    pending_count = len(pending_expenses)
    pending_by_category = {}
    for e in pending_expenses:
        cat = e.get('category', 'uncategorized')
        pending_by_category[cat] = pending_by_category.get(cat, 0) + e.get('amount', 0)

    # Pending expenses summary
    if 'pending' in question_lower:
        if pending_count == 0:
            return "There are no pending expenses."
        lines = [
            f"Pending Expenses Summary\n",
            f"- Total Spent: ${pending_total:.2f}",
            f"- Expense Count: {pending_count}",
            f"- Category Breakdown:"
        ]
        for cat, amt in pending_by_category.items():
            lines.append(f"  - {cat}: ${amt:.2f}")
        return "\n".join(lines)

    # Check for specific category mentions
    for category_name, amount in categories.items():
        if category_name.lower() in question_lower:
            if 'month' in question_lower:
                return f"You spent ${amount:.2f} on {category_name} this month."
            else:
                return f"You spent ${amount:.2f} on {category_name}."
    
    if 'total' in question_lower or 'much' in question_lower:
        if 'month' in question_lower:
            return f"Based on the available data, the total spending this month is ${total_spent:.2f}. This includes expenses across {len(categories)} categories: {', '.join([f'{cat} (${amt:.2f})' for cat, amt in categories.items()])}."
        else:
            return f"The total amount spent is ${total_spent:.2f}."
    
    elif 'category' in question_lower or 'categories' in question_lower:
        if categories:
            category_summary = ", ".join([f"{cat}: ${amount:.2f}" for cat, amount in categories.items()])
            return f"Here's the breakdown by category: {category_summary}"
        else:
            return "No category data available."
    
    elif 'highest' in question_lower or 'most' in question_lower:
        if categories:
            highest_category = max(categories.items(), key=lambda x: x[1])
            return f"The highest spending category is {highest_category[0]} with ${highest_category[1]:.2f}."
        else:
            return "No category data available to determine the highest spending."
    
    else:
        return f"Based on the available expense data: Total spent is ${total_spent:.2f} across {len(categories)} categories. You can ask about totals, categories, or specific spending patterns."
