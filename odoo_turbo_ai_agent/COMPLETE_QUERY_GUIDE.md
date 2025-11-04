# 🚀 Enhanced Turbo AI Query Guide: Complete Odoo Intelligence

## 🎯 NEW FEATURES: Comprehensive Addon Intelligence

### 🏢 ADDON INFORMATION QUERIES
**Get detailed information about any Odoo addon:**
- `"addon crm"` → Complete CRM module information
- `"addon account"` → Accounting module details  
- `"list all addons"` → All installed addons by importance
- `"addon sales"` → Sales module information

### 📊 ENHANCED ANALYTICS QUERIES
**Advanced reporting and analytics:**
- `"sales analytics"` → Revenue trends, top customers, order statistics
- `"inventory analytics"` → Stock levels, low stock alerts, product metrics
- `"customer analytics"` → Customer behavior and revenue analysis
- `"monthly revenue report"` → Detailed revenue breakdown

### 🔍 INTELLIGENT SEARCH ACROSS ALL MODULES
**Multi-model search capabilities:**
- `"search for ABC Company"` → Finds across partners, orders, invoices
- `"find John"` → Searches employees, users, contacts
- `"look for laptop"` → Product search with variants and details

## 📋 Available Models and Their States

### 💰 SALES ORDERS (`sale.order`)
**States you can search for:**
- `draft` → "Quotation" 
- `sent` → "Quotation Sent"
- `sale` → "Sales Order" (Confirmed)
- `cancel` → "Cancelled"

**Invoice Status:**
- `to invoice` → "To Invoice"
- `invoiced` → "Fully Invoiced" 
- `upselling` → "Upselling Opportunity"
- `no` → "Nothing to Invoice"

**Example Queries:**
- "show draft quotations above $1000"
- "list confirmed sales orders this month"
- "find cancelled orders from customer ABC"
- "show quotations expiring this week"

---

### 📄 INVOICES & BILLS (`account.move`)
**Types:**
- `out_invoice` → "Customer Invoice"
- `in_invoice` → "Vendor Bill"
- `out_refund` → "Customer Credit Note"
- `in_refund` → "Vendor Credit Note"

**States:**
- `draft` → "Draft"
- `posted` → "Posted"
- `cancel` → "Cancelled"

**Payment States:**
- `not_paid` → "Not Paid"
- `in_payment` → "In Payment"
- `paid` → "Paid"
- `partial` → "Partially Paid"
- `reversed` → "Reversed"

**Example Queries:**
- "show unpaid customer invoices"
- "list vendor bills this month"
- "find credit notes above $500"
- "show overdue invoices"

---

### 🛒 PURCHASE ORDERS (`purchase.order`)
**States:**
- `draft` → "RFQ" (Request for Quotation)
- `sent` → "RFQ Sent"
- `to approve` → "To Approve"
- `purchase` → "Purchase Order"
- `done` → "Locked"
- `cancel` → "Cancelled"

**Example Queries:**
- "show draft RFQs"
- "list approved purchase orders"
- "find orders pending approval"
- "show POs above $5000"

---

### 📦 DELIVERIES & STOCK (`stock.picking`)
**Types:**
- `incoming` → "Receipts"
- `outgoing` → "Delivery Orders"
- `internal` → "Internal Transfers"

**States:**
- `draft` → "Draft"
- `waiting` → "Waiting Another Move"
- `confirmed` → "Waiting Availability"
- `assigned` → "Ready"
- `done` → "Done"
- `cancel` → "Cancelled"

**Example Queries:**
- "show today's deliveries"
- "list pending receipts" 
- "find ready deliveries"
- "show completed transfers"

---

### 👥 CUSTOMERS & SUPPLIERS (`res.partner`)
**Key Fields:**
- `is_company` → True/False
- `customer_rank` → Customer ranking
- `supplier_rank` → Supplier ranking

**Example Queries:**
- "show customers from USA"
- "list suppliers with high ranking"
- "find companies in New York"
- "show partners with gmail email"

---

### 📦 PRODUCTS (`product.product`)
**Types:**
- `consu` → "Consumable"
- `service` → "Service"
- `product` → "Storable Product"

**Example Queries:**
- "find product Drawer Black"
- "show products under $100"
- "list low stock items"
- "find service products"

---

### 👷 EMPLOYEES (`hr.employee`)
**Example Queries:**
- "list IT department employees"
- "find employee John Smith"
- "show managers only"
- "list employees hired this year"

---

### 📋 PROJECTS & TASKS (`project.task`)
**Example Queries:**
- "show my open tasks"
- "list overdue tasks"
- "find high priority tasks"
- "show completed tasks this week"

---

### 🎯 LEADS & OPPORTUNITIES (`crm.lead`)
**Types:**
- `lead` → "Lead"
- `opportunity` → "Opportunity"

**Example Queries:**
- "show hot leads"
- "list my opportunities"
- "find leads above $10k"
- "show converted opportunities"

---

## � NEW API ENDPOINTS

### Enhanced Endpoints:
- `POST /mcp/api/chat/process` → Enhanced AI-driven query processing
- `GET /mcp/api/addons/analyze` → Complete addon analysis  
- `POST /mcp/api/addons/search` → Search addons by keyword
- `POST /mcp/api/query/generate` → AI-powered SQL generation

### Addon Analysis Features:
```bash
GET /mcp/api/addons/analyze
# Returns: installed addons, categories, dependencies, recommendations
```

### Smart Query Generation:
```bash
POST /mcp/api/query/generate
{
  "description": "show monthly revenue trends for this year"
}
# Returns: SQL query + Odoo domain + explanation
```

## �💬 How to Ask for Specific Details

### 🆕 ENHANCED Examples:
- **"addon crm information"** → Complete CRM module details with models and use cases
- **"sales analytics this month"** → Revenue, orders, top customers analysis
- **"search for customer ABC"** → Multi-model search across partners, orders, invoices
- **"inventory analytics report"** → Stock levels, low stock alerts, product metrics

### ✅ GOOD Examples:
- **"show me draft sales orders above $1000"** → Gets specific orders with amount filter
- **"find unpaid customer invoices from this month"** → Specific invoices with date filter  
- **"list employees in IT department"** → Specific department filter
- **"show products with quantity below 10"** → Stock level filter

### ❌ Avoid Vague Queries:
- "show me stuff" → Too vague
- "find data" → No specific model
- "list things" → No clear intent

## 🚀 ENHANCED Pro Tips for Maximum Intelligence

1. **🏢 Leverage Addon Intelligence:**
   - ✅ "addon crm" → Get complete module information
   - ✅ "list accounting addons" → Find related modules
   - ✅ "addon recommendations" → Smart suggestions

2. **📊 Use Advanced Analytics:**
   - ✅ "sales analytics this quarter" → Comprehensive revenue analysis
   - ✅ "inventory dashboard" → Stock and product metrics
   - ✅ "customer behavior report" → Advanced customer insights

3. **🔍 Smart Search Capabilities:**
   - ✅ "search everywhere for ABC" → Multi-model search
   - ✅ "find all John records" → Cross-module person search
   - ✅ "look for product laptops" → Enhanced product discovery

4. **⚡ Context-Aware Queries:**
   - ✅ "show my department employees" → Role-based filtering
   - ✅ "recent activity summary" → Time-based intelligence
   - ✅ "related customer data" → Relationship mapping

5. **💡 AI-Generated Suggestions:**
   - The system now provides intelligent follow-up queries
   - Related queries based on your current search
   - Contextual recommendations for deeper insights

## 🎯 Traditional Pro Tips Still Apply

1. **Be Specific with States:**
   - ✅ "show confirmed sales orders" 
   - ❌ "show orders"

2. **Use Amount Filters:**
   - ✅ "find invoices above $500"
   - ✅ "show orders under $100"

3. **Include Time Periods:**
   - ✅ "list orders this month"
   - ✅ "show invoices from last week"

4. **Specify Customer/Supplier:**
   - ✅ "find orders from customer ABC"
   - ✅ "show invoices for supplier XYZ"

5. **Use Status Filters:**
   - ✅ "show unpaid invoices"
   - ✅ "list overdue tasks"

## 🌐 API Usage

Single endpoint for everything:
```bash
POST /mcp/api/chat/process
{
  "message": "your specific query here"
}
```

## 📊 Response Structure

Every response includes:
- ✅ **Query Summary**: What was searched
- ✅ **Results**: Actual data with relationships
- ✅ **Metadata**: Model info and available fields
- ✅ **Suggestions**: Related queries you can try
- ✅ **Help**: State information and tips

**Example Response:**
```json
{
  "success": true,
  "model": "sale.order",
  "results": {
    "count": 5,
    "records": [...],
    "showing": "Showing 5 of 23 records"
  },
  "metadata": {
    "available_fields": [...],
    "common_filters": [...]
  },
  "suggestions": [
    "Try: 'show confirmed sales orders'",
    "Try: 'list orders above $1000'"
  ]
}
```

---

---

## 🔄 ENHANCED Response Features

### 🆕 Intelligent Response Structure:
- **Query Type Detection**: Automatically identifies search, analytics, addon info
- **Addon Context**: Provides relevant module information  
- **Related Queries**: Suggests follow-up questions
- **Enhanced Metadata**: Comprehensive field and relationship info
- **Smart Routing**: Routes complex queries to specialized handlers

### 🆕 Emergency Fallback System:
- Multiple processing strategies ensure queries always get answered
- Intelligent error recovery with helpful guidance
- Contextual suggestions when processing fails

### 🆕 Real-time Intelligence:
- Timestamp tracking for all queries
- Method tracking (AI, direct, fallback)
- Performance optimization with caching

---

**🎉 NOW ENHANCED: Ask for ANY specific data across ALL Odoo modules and get intelligent, comprehensive, structured responses with addon intelligence! 🚀**

## 🌟 Quick Start Examples:

```bash
# Addon Intelligence
"addon crm" → Complete CRM information
"list all addons" → All modules by importance

# Advanced Analytics  
"sales analytics" → Revenue trends + top customers
"inventory analytics" → Stock levels + alerts

# Smart Search
"search for ABC Company" → Multi-model results
"find employee John" → Cross-module search

# Enhanced Queries
"show unpaid invoices with analytics" → Invoices + insights
"draft orders with customer details" → Orders + relationships
```