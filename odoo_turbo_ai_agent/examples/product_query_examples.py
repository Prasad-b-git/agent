"""
Example usage of the enhanced MCP client for product queries within Odoo.
This file demonstrates how to use the new functionality from within Odoo models or views.
"""

from odoo import models, api


class ProductQueryExample(models.TransientModel):
    """Example model showing how to use the MCP client for product queries"""
    _name = 'product.query.example'
    _description = 'Product Query Example'

    @api.model
    def example_list_all_products(self):
        """Example: List all active products"""
        mcp_client = self.env['mcp.client']
        result = mcp_client.list_active_products_direct(limit=50)
        return result

    @api.model
    def example_process_natural_language(self):
        """Example: Process natural language prompts"""
        mcp_client = self.env['mcp.client']
        
        # Examples of natural language prompts that work
        prompts = [
            "list all active products",
            "show me products containing laptop",
            "find products with price over 100",
            "get details for product ID 1"
        ]
        
        results = {}
        for prompt in prompts:
            try:
                result = mcp_client.process_prompt(prompt)
                results[prompt] = result
            except Exception as e:
                results[prompt] = f"Error: {str(e)}"
        
        return results

    @api.model
    def example_search_products(self):
        """Example: Search for specific products"""
        # This would use the direct client approach
        from odoo.addons.odoo_turbo_ai_agent.models.mcp_client import MCPClientPython
        
        client = MCPClientPython(None, self.env)
        
        # Search for products
        search_results = []
        search_terms = ['laptop', 'mouse', 'chair']
        
        for term in search_terms:
            result = client._handle_search_products(search_term=term, limit=10)
            search_results.append({
                'search_term': term,
                'result': result
            })
        
        return search_results

    @api.model
    def example_get_product_details(self, product_id):
        """Example: Get detailed information about a product"""
        from odoo.addons.odoo_turbo_ai_agent.models.mcp_client import MCPClientPython
        
        client = MCPClientPython(None, self.env)
        result = client._handle_get_product_details(product_id=product_id)
        return result


# Example usage in a controller or view:
"""
# In a controller method:
def my_controller_method(self):
    example_model = request.env['product.query.example']
    
    # List products
    products = example_model.example_list_all_products()
    
    # Process natural language
    nl_results = example_model.example_process_natural_language()
    
    # Search products
    search_results = example_model.example_search_products()
    
    return {
        'products': products,
        'natural_language_results': nl_results,
        'search_results': search_results
    }

# In a Python shell or script:
# Access via XML-RPC or Odoo shell:
result = env['mcp.client'].process_prompt("list all active products")
print(result)
"""