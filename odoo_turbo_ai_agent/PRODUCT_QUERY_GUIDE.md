# Product Query Integration Guide

This document explains how to use the enhanced MCP client to query active products from your Odoo database using natural language prompts.

## 🚀 Features

The enhanced MCP client now supports:

1. **Natural Language Product Queries** - Ask questions like "list all active products"
2. **Direct Product Listing** - Get structured product data
3. **Product Search** - Search by name or reference code
4. **Detailed Product Information** - Get comprehensive product details
5. **RESTful API Endpoints** - Access via HTTP requests

## 📋 Available Tools

### 1. List Active Products
```python
# Direct method
result = env['mcp.client'].list_active_products_direct(limit=100)

# Natural language
result = env['mcp.client'].process_prompt("list all active products")
```

### 2. Search Products
```python
# Via API endpoint: POST /mcp/api/products/search
{
    "search_term": "laptop",
    "limit": 50
}
```

### 3. Get Product Details
```python
# Natural language
result = env['mcp.client'].process_prompt("get details for product ID 1")
```

## 🌐 API Endpoints

### List Products
- **URL**: `/mcp/api/products/list`
- **Method**: GET/POST
- **Parameters**: `limit` (optional, default: 100)

### Search Products
- **URL**: `/mcp/api/products/search`
- **Method**: POST
- **Parameters**: 
  - `search_term` (required)
  - `limit` (optional, default: 50)

### Process Natural Language
- **URL**: `/mcp/api/chat/process`
- **Method**: POST
- **Parameters**: `message` (required)

## 💡 Example Usage

### cURL Examples

```bash
# List all products
curl -X GET 'http://your-odoo-domain/mcp/api/products/list' \
  -H 'Content-Type: application/json' \
  -d '{"limit": 50}'

# Search for products
curl -X POST 'http://your-odoo-domain/mcp/api/products/search' \
  -H 'Content-Type: application/json' \
  -d '{"search_term": "laptop", "limit": 10}'

# Natural language query
curl -X POST 'http://your-odoo-domain/mcp/api/chat/process' \
  -H 'Content-Type: application/json' \
  -d '{"message": "list all active products"}'
```

### Python Examples

```python
# In Odoo shell or model
# List products directly
products = env['mcp.client'].list_active_products_direct(limit=20)

# Process natural language prompts
result = env['mcp.client'].process_prompt("show me all products with laptop in the name")

# Use the MCP client directly
from odoo.addons.odoo_turbo_ai_agent.models.mcp_client import MCPClientPython
client = MCPClientPython(None, env)
search_result = client._handle_search_products(search_term="chair", limit=10)
```

## 🎯 Natural Language Examples

You can now use natural language prompts like:

- "list all active products"
- "show me products containing laptop"
- "find products with price over 100"
- "get details for product ID 1"
- "search for wireless mouse"
- "show me all electronics products"

## 📊 Response Format

### Product List Response
```json
{
  "total_count": 5,
  "products": [
    {
      "id": 1,
      "name": "Laptop Computer",
      "default_code": "LAP001",
      "list_price": "999.00"
    }
  ],
  "message": "Found 5 active products"
}
```

### Product Search Response
```json
{
  "search_term": "laptop",
  "total_count": 2,
  "products": [...],
  "message": "Found 2 products matching 'laptop'"
}
```

### Product Details Response
```json
{
  "product": {
    "id": 1,
    "name": "Laptop Computer",
    "default_code": "LAP001",
    "list_price": "999.00",
    "standard_price": "750.00",
    "categ_id": "Electronics",
    "qty_available": 15.0,
    "active": true
  },
  "message": "Details for product: Laptop Computer"
}
```

## 🔧 Configuration

1. Ensure the `odoo_turbo_ai_agent` module is installed
2. Configure your OpenAI API key (if using natural language processing)
3. Set up MCP client configuration (optional for direct queries)

## 🚨 Error Handling

The system includes comprehensive error handling:

- Missing dependencies
- Invalid search terms
- Product not found
- Database connection issues
- API key configuration problems

## 📚 Advanced Usage

For advanced use cases, you can:

1. Extend the `MCPClientPython` class with custom handlers
2. Add new Odoo tools to the `odoo_tools` dictionary
3. Create custom API endpoints for specific business logic
4. Integrate with external MCP servers for additional functionality

## 🧪 Testing

Run the test script to verify functionality:
```bash
python3 test_product_query.py
```

This will show sample responses and API endpoint information.