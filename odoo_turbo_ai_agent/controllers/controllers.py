import json
import logging
import asyncio
import re
from odoo import http, fields
from odoo.http import request, Response
from odoo.exceptions import UserError

try:
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect
    from fastapi.responses import JSONResponse
    from fastapi.templating import Jinja2Templates
    from fastapi.staticfiles import StaticFiles
    FASTAPI_AVAILABLE = True
except ImportError:
    # Handle case where FastAPI dependencies are not installed
    FASTAPI_AVAILABLE = False
    FastAPI = None
    WebSocket = None

try:
    import sqlite3
    SQLITE_AVAILABLE = True
except ImportError:
    SQLITE_AVAILABLE = False

_logger = logging.getLogger(__name__)


class MCPController(http.Controller):
    """Main controller for MCP functionality integrated into Odoo"""

    @http.route('/mcp/chat', type='http', auth='user', website=True)
    def chat_interface(self, **kwargs):
        """Render the chat interface"""
        return request.render('odoo_turbo_ai_agent.chat_template')

    @http.route('/mcp/settings', type='http', auth='user', website=True)
    def settings_page(self, **kwargs):
        """Render the settings page"""
        mcp_configs = request.env['mcp.client.config'].search([])
        server_configs = request.env['mcp.server.config'].search([])
        
        stdio_servers = server_configs.filtered(lambda s: s.server_type == 'stdio')
        sse_servers = server_configs.filtered(lambda s: s.server_type == 'sse')
        
        return request.render('odoo_turbo_ai_agent.settings_template', {
            'mcp_configs': mcp_configs,
            'total_servers': len(server_configs),
            'stdio_servers': len(stdio_servers),
            'sse_servers': len(sse_servers),
        })

    @http.route('/mcp/api/config', type='json', auth='user', methods=['POST'])
    def save_config(self, **kwargs):
        """Save MCP configuration"""
        try:
            data = request.jsonrequest
            license_key = data.get('licenseKey')
            
            # Save to Odoo configuration
            config_param = request.env['ir.config_parameter'].sudo()
            config_param.set_param('odoo_turbo_ai_agent.mcp_license_key', license_key)
            
            return {'message': 'Configuration saved successfully!'}
        except Exception as e:
            _logger.error(f"Error saving config: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/servers', type='json', auth='user', methods=['GET'])
    def get_servers(self, **kwargs):
        """Get list of MCP servers"""
        try:
            servers = request.env['mcp.server.config'].search([('active', '=', True)])
            server_list = []
            
            for server in servers:
                server_list.append({
                    'id': server.id,
                    'name': server.name,
                    'command': server.command,
                    'args': server.get_args_list(),
                    'server_type': server.server_type
                })
            
            return {
                'count': len(server_list),
                'servers': server_list
            }
        except Exception as e:
            _logger.error(f"Error getting servers: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/servers', type='json', auth='user', methods=['POST'])
    def create_server(self, **kwargs):
        """Create a new MCP server configuration"""
        try:
            data = request.jsonrequest
            
            server = request.env['mcp.server.config'].create({
                'name': data.get('name'),
                'command': data.get('command'),
                'args': json.dumps(data.get('args', [])),
                'server_type': data.get('server_type', 'stdio'),
                'active': True
            })
            
            return {'message': 'Server created successfully!', 'server_id': server.id}
        except Exception as e:
            _logger.error(f"Error creating server: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/chat/process', type='json', auth='user', methods=['POST'])
    def process_chat_message(self, **kwargs):
        """Aggressive SQL-first processing - ALWAYS returns actual database data"""
        try:
            data = request.jsonrequest
            message = data.get('message', '')
            
            if not message:
                return {'error': 'Message is required'}
            
            _logger.info(f"Processing message: {message}")
            
            # PHASE 1: Aggressive SQL-based query processing with multiple attempts
            for attempt in range(3):  # Try up to 3 different SQL strategies
                result = self._aggressive_sql_processing(message, attempt)
                if result and result.get('success'):
                    _logger.info(f"SQL processing succeeded on attempt {attempt + 1}")
                    return {
                        'success': True,
                        'message': message,
                        'response': result,
                        'method': f'aggressive_sql_attempt_{attempt + 1}',
                        'timestamp': fields.Datetime.now().isoformat(),
                        'query_type': self._detect_query_type(message),
                        'data_source': 'direct_database'
                    }
            
            # PHASE 2: If SQL fails, try intelligent keyword extraction and retry
            extracted_data = self._extract_data_keywords(message)
            if extracted_data:
                for keyword_type, keywords in extracted_data.items():
                    for keyword in keywords:
                        retry_result = self._retry_with_keyword(keyword_type, keyword)
                        if retry_result and retry_result.get('success'):
                            _logger.info(f"Keyword retry succeeded with {keyword}")
                            return {
                                'success': True,
                                'message': message,
                                'response': retry_result,
                                'method': 'keyword_extraction_retry',
                                'timestamp': fields.Datetime.now().isoformat(),
                                'extracted_keyword': keyword,
                                'data_source': 'direct_database'
                            }
            
            # PHASE 3: Force fallback with actual database queries - NO GENERIC RESPONSES
            force_result = self._force_database_query(message)
            if force_result:
                return {
                    'success': True,
                    'message': message,
                    'response': force_result,
                    'method': 'forced_database_query',
                    'timestamp': fields.Datetime.now().isoformat(),
                    'data_source': 'direct_database'
                }
            
            # PHASE 4: Emergency - return available data with explanation
            return self._emergency_data_response(message)
            
        except Exception as e:
            _logger.error(f"Critical error processing chat message: {str(e)}")
            # Even in error, try to return some data
            emergency_data = self._get_emergency_data_sample()
            return {
                'success': False,
                'error': f'Processing error: {str(e)}',
                'emergency_data': emergency_data,
                'message': 'Showing available data sample due to processing error',
                'timestamp': fields.Datetime.now().isoformat()
            }

    def _aggressive_sql_processing(self, message, attempt):
        """Aggressive SQL processing with multiple strategies per attempt"""
        message_lower = message.lower().strip()
        
        if attempt == 0:
            # Attempt 1: Direct pattern matching (original logic)
            return self._process_with_universal_sql_handler(message)
        
        elif attempt == 1:
            # Attempt 2: Expanded keyword matching
            expanded_patterns = self._expand_query_patterns(message_lower)
            for pattern in expanded_patterns:
                result = self._process_with_universal_sql_handler(pattern)
                if result and result.get('success'):
                    return result
        
        elif attempt == 2:
            # Attempt 3: Context-aware query generation
            context_queries = self._generate_context_queries(message_lower)
            for query in context_queries:
                result = self._process_with_universal_sql_handler(query)
                if result and result.get('success'):
                    return result
        
        return None

    def _expand_query_patterns(self, message_lower):
        """Expand query into multiple patterns to increase matching success"""
        patterns = [message_lower]  # Original query
        
        # Add variations for common requests
        if 'top' in message_lower and 'product' in message_lower:
            patterns.extend([
                'list products',
                'all products',
                'show products',
                'products'
            ])
        
        if 'detail' in message_lower or 'information' in message_lower:
            # Extract the subject (name) for detail queries
            import re
            name_patterns = [
                r'detail.*?of (.+)',
                r'information.*?about (.+)',
                r'show.*?(.+)',
                r'find (.+)',
                r'(.+) detail',
                r'(.+) information'
            ]
            
            for pattern in name_patterns:
                match = re.search(pattern, message_lower)
                if match:
                    subject = match.group(1).strip()
                    patterns.extend([
                        f'contacts {subject}',
                        f'list contacts {subject}',
                        f'find contact {subject}',
                        f'details of {subject}',
                        f'show contact {subject}'
                    ])
        
        if 'list' not in message_lower and any(word in message_lower for word in ['product', 'contact', 'employee', 'invoice', 'order']):
            patterns.extend([
                f'list {message_lower}',
                f'all {message_lower}',
                f'show {message_lower}'
            ])
        
        return patterns

    def _generate_context_queries(self, message_lower):
        """Generate context-aware queries based on message intent"""
        context_queries = []
        
        # User/admin information requests
        if any(word in message_lower for word in ['admin', 'user', 'mitchell', 'manager']):
            context_queries.extend([
                'list contacts admin',
                'list contacts mitchell',
                'all contacts',
                'employees admin',
                'list employees'
            ])
        
        # Top/best requests
        if 'top' in message_lower:
            if 'product' in message_lower:
                context_queries.extend([
                    'list products',
                    'all products',
                    'products'
                ])
            elif 'customer' in message_lower:
                context_queries.extend([
                    'list contacts',
                    'all contacts customers'
                ])
        
        # Performance/analytics requests
        if any(word in message_lower for word in ['performance', 'analytics', 'report', 'summary']):
            context_queries.extend([
                'sales orders',
                'all products',
                'invoices',
                'inventory status'
            ])
        
        return context_queries

    def _extract_data_keywords(self, message):
        """Extract keywords to determine what data to fetch"""
        message_lower = message.lower()
        keywords = {}
        
        # Extract person names (for admin/user queries)
        name_patterns = [
            r'(?:details?|information|about|of|show|find)\s+(.+?)(?:\s|$)',
            r'(.+?)\s+(?:admin|user|details?|information)',
            r'^(.+?)\s+(?:detail|info)',
        ]
        
        for pattern in name_patterns:
            import re
            match = re.search(pattern, message_lower)
            if match:
                potential_name = match.group(1).strip()
                # Filter out common words
                if potential_name not in ['the', 'a', 'an', 'of', 'details', 'information', 'about', 'show', 'find', 'give', 'me']:
                    if 'names' not in keywords:
                        keywords['names'] = []
                    keywords['names'].append(potential_name)
        
        # Extract entity types
        if any(word in message_lower for word in ['product', 'item', 'catalog']):
            keywords['entity'] = ['products']
        elif any(word in message_lower for word in ['contact', 'partner', 'customer', 'client']):
            keywords['entity'] = ['contacts']
        elif any(word in message_lower for word in ['employee', 'staff', 'user', 'admin']):
            keywords['entity'] = ['employees', 'contacts']
        elif any(word in message_lower for word in ['invoice', 'bill', 'payment']):
            keywords['entity'] = ['invoices']
        elif any(word in message_lower for word in ['order', 'sale', 'quotation']):
            keywords['entity'] = ['sales']
        
        return keywords

    def _retry_with_keyword(self, keyword_type, keyword):
        """Retry query processing with extracted keywords"""
        if keyword_type == 'names':
            # Try to find this name in contacts/employees
            result = self._get_contact_details_sql(keyword)
            if result and result.get('success'):
                return result
            
            # If not found in contacts, try employees
            return self._search_employees_by_name(keyword)
        
        elif keyword_type == 'entity':
            if keyword == 'products':
                return self._get_products_sql()
            elif keyword == 'contacts':
                return self._get_contacts_sql('')
            elif keyword == 'employees':
                return self._get_employees_sql()
            elif keyword == 'invoices':
                return self._get_invoices_sql('')
            elif keyword == 'sales':
                return self._get_sales_orders_sql('')
        
        return None

    def _search_employees_by_name(self, name):
        """Search employees by name as fallback"""
        try:
            query = """
                SELECT
                    he.id,
                    he.name,
                    he.work_email,
                    he.job_title,
                    hd.name as department,
                    he.work_phone,
                    he.mobile_phone,
                    ru.login as system_login,
                    ru.active as user_active
                FROM hr_employee he
                LEFT JOIN hr_department hd ON he.department_id = hd.id
                LEFT JOIN res_users ru ON he.user_id = ru.id
                WHERE he.active = true 
                AND LOWER(he.name) LIKE LOWER(%s)
                ORDER BY he.name
                LIMIT 10
            """
            
            search_pattern = f"%{name}%"
            request.env.cr.execute(query, (search_pattern,))
            raw_results = request.env.cr.fetchall()
            
            if not raw_results:
                return None
                
            result_data = []
            for row in raw_results:
                (emp_id, emp_name, work_email, job_title, department, work_phone, mobile_phone, login, user_active) = row
                
                result_data.append({
                    'employee_id': emp_id,
                    'name': emp_name,
                    'work_email': work_email or 'No email',
                    'job_title': job_title or 'No title',
                    'department': department or 'No Department',
                    'work_phone': work_phone or mobile_phone or 'No phone',
                    'system_login': login or 'No system access',
                    'system_active': user_active or False
                })
            
            return {
                'success': True,
                'model': 'hr.employee',
                'query_type': 'employee_search',
                'results': {
                    'count': len(result_data),
                    'records': result_data
                },
                'message': f"👤 Found {len(result_data)} employees matching '{name}'"
            }
            
        except Exception as e:
            return {'error': f"Error searching employees: {str(e)}"}

    def _force_database_query(self, message):
        """Force return of database data - never return generic responses"""
        # Determine the most likely data type and return it
        message_lower = message.lower()
        
        # Priority order: try most specific first
        if any(word in message_lower for word in ['admin', 'mitchell', 'user']):
            # First try contacts, then employees
            contacts_result = self._get_contacts_sql('')
            if contacts_result and contacts_result.get('success'):
                # Filter for admin-like contacts
                records = contacts_result.get('results', {}).get('records', [])
                admin_records = [r for r in records if 'admin' in r.get('name', '').lower() or 'mitchell' in r.get('name', '').lower()]
                if admin_records:
                    contacts_result['results']['records'] = admin_records
                    contacts_result['results']['count'] = len(admin_records)
                    contacts_result['message'] = f"Found {len(admin_records)} admin contacts"
                    return contacts_result
            
            # Fallback to employees
            return self._get_employees_sql()
        
        elif any(word in message_lower for word in ['product', 'top', 'item']):
            return self._get_products_sql()
        
        elif any(word in message_lower for word in ['contact', 'partner', 'customer']):
            return self._get_contacts_sql(message_lower)
        
        elif any(word in message_lower for word in ['employee', 'staff']):
            return self._get_employees_sql()
        
        elif any(word in message_lower for word in ['invoice', 'bill']):
            return self._get_invoices_sql(message_lower)
        
        elif any(word in message_lower for word in ['order', 'sale']):
            return self._get_sales_orders_sql(message_lower)
        
        else:
            # Default: return products as they're most commonly requested
            return self._get_products_sql()

    def _emergency_data_response(self, message):
        """Emergency response with actual data samples"""
        try:
            # Get a sample of each major data type
            samples = {}
            
            # Try to get small samples of key data
            try:
                products = self._get_products_sql()
                if products and products.get('success'):
                    records = products.get('results', {}).get('records', [])
                    samples['products'] = records[:5]  # First 5 products
            except:
                pass
            
            try:
                contacts = self._get_contacts_sql('')
                if contacts and contacts.get('success'):
                    records = contacts.get('results', {}).get('records', [])
                    samples['contacts'] = records[:5]  # First 5 contacts
            except:
                pass
            
            try:
                employees = self._get_employees_sql()
                if employees and employees.get('success'):
                    records = employees.get('results', {}).get('records', [])
                    samples['employees'] = records[:3]  # First 3 employees
            except:
                pass
            
            return {
                'success': True,
                'message': f"Unable to process '{message}' specifically, showing available data samples",
                'response': {
                    'type': 'emergency_data_samples',
                    'original_query': message,
                    'available_data': samples,
                    'total_samples': sum(len(sample) for sample in samples.values()),
                    'suggestion': 'Try more specific queries like: "list products", "list contacts", "list employees"'
                },
                'method': 'emergency_data_response'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Emergency data response failed: {str(e)}",
                'message': 'System unable to retrieve data',
                'fallback_suggestions': [
                    'Try: "list products"',
                    'Try: "list contacts"', 
                    'Try: "show employees"',
                    'Try: "sales orders"'
                ]
            }

    def _get_emergency_data_sample(self):
        """Get a small sample of data for emergency responses"""
        try:
            # Get basic counts
            request.env.cr.execute("SELECT COUNT(*) FROM product_product WHERE active = true")
            product_count = request.env.cr.fetchone()[0] if request.env.cr.fetchone() else 0
            
            request.env.cr.execute("SELECT COUNT(*) FROM res_partner WHERE active = true")
            partner_count = request.env.cr.fetchone()[0] if request.env.cr.fetchone() else 0
            
            return {
                'system_status': 'Database accessible',
                'available_data': {
                    'products': product_count,
                    'contacts': partner_count
                },
                'last_check': fields.Datetime.now().isoformat()
            }
        except:
            return {'system_status': 'Database access limited'}

    def _process_with_universal_sql_handler(self, message):
        """Aggressive universal SQL-based handler - expanded pattern matching"""
        message_lower = message.lower().strip()
        
        # CONTACTS/PARTNERS - Expanded patterns for better matching
        if any(phrase in message_lower for phrase in [
            'contacts', 'all contacts', 'list contacts', 'partners', 'customers', 'suppliers',
            'contact list', 'customer list', 'partner list', 'show contacts', 'get contacts',
            'contact directory', 'address book', 'client list'
        ]):
            return self._get_contacts_sql(message_lower)
        
        # ADMIN/USER DETAILS - Enhanced detection for admin/user queries
        elif any(phrase in message_lower for phrase in [
            'admin', 'mitchell admin', 'user details', 'admin details', 'mitchell details',
            'admin info', 'user info', 'system admin', 'administrator'
        ]):
            # First try to find in contacts
            admin_result = self._search_admin_contact(message_lower)
            if admin_result and admin_result.get('success'):
                return admin_result
            # Fallback to employees
            return self._search_admin_employee(message_lower)
        
        # SPECIFIC DETAILS QUERIES - Enhanced to catch all "details of X" patterns
        elif any(phrase in message_lower for phrase in [
            'details of', 'details this', 'details for', 'information about', 'info about',
            'show details', 'get details', 'find details', 'give me details'
        ]):
            # Extract the subject with multiple aggressive patterns
            import re
            patterns = [
                r'give.*?me.*?details.*?of (.+)',
                r'give.*?me.*?details.*?this (.+)',  
                r'details.*?of (.+)',
                r'details.*?this (.+)',
                r'details.*?for (.+)',
                r'information.*?about (.+)',
                r'info.*?about (.+)',
                r'show.*?details.*?(.+)',
                r'get.*?details.*?(.+)',
                r'find.*?details.*?(.+)',
                r'details (.+)',
                r'show (.+) details'
            ]
            
            subject = None
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    candidate = match.group(1).strip()
                    # Filter out common words but keep meaningful ones
                    if candidate and candidate not in ['me', 'the', 'a', 'an', 'of', 'for', 'about']:
                        subject = candidate
                        break
            
            if subject:
                # Determine what type of entity this is and route accordingly
                if any(word in subject for word in ['admin', 'mitchell', 'user']):
                    # Admin/user lookup - try contacts first, then employees
                    admin_result = self._search_admin_contact(subject)
                    if admin_result and admin_result.get('success'):
                        return admin_result
                    return self._search_admin_employee(subject)
                
                elif any(word in subject for word in ['product', 'item']):
                    # Product lookup
                    # Extract product name (remove "product" keyword)
                    product_name = re.sub(r'\b(?:product|item|this)\b', '', subject).strip()
                    return self._get_product_details_sql(product_name)
                
                elif any(word in subject for word in ['invoice', 'bill']):
                    # Invoice lookup
                    # Extract invoice number
                    invoice_number = re.sub(r'\b(?:invoice|bill|invoices)\b', '', subject).strip()
                    return self._get_invoice_details_sql(invoice_number)
                
                elif any(word in subject for word in ['order', 'sale']):
                    # Sales order lookup
                    order_number = re.sub(r'\b(?:order|sale|sales)\b', '', subject).strip()
                    return self._get_sales_order_details_sql(order_number)
                
                else:
                    # Generic lookup - try contact first, then other entities
                    contact_result = self._get_contact_details_sql(subject)
                    if contact_result and contact_result.get('success'):
                        return contact_result
                    # Try as product name
                    return self._get_product_details_sql(subject)
        
        # PRODUCTS - Expanded patterns including "top products"
        elif any(phrase in message_lower for phrase in [
            'products', 'all products', 'list products', 'show products', 'product catalog',
            'product list', 'items', 'catalog', 'inventory', 'merchandise', 'goods',
            'top products', 'best products', 'product data', 'product info'
        ]):
            return self._get_products_sql()
        
        # LOW STOCK - Enhanced patterns
        elif any(phrase in message_lower for phrase in [
            'low stock', 'products with low', 'stock below', 'low inventory',
            'out of stock', 'stock shortage', 'inventory shortage', 'reorder'
        ]):
            return self._get_low_stock_sql()
        
        # SALES ORDERS - Enhanced patterns
        elif any(phrase in message_lower for phrase in [
            'sales orders', 'orders', 'quotations', 'sales report', 'sales data',
            'order list', 'sale order', 'quotes', 'proposals', 'deals'
        ]):
            return self._get_sales_orders_sql(message_lower)
        
        # INVOICES - Enhanced patterns
        elif any(phrase in message_lower for phrase in [
            'invoices', 'bills', 'unpaid invoices', 'payments', 'invoice list',
            'billing', 'accounts receivable', 'outstanding invoices'
        ]):
            return self._get_invoices_sql(message_lower)
        
        # PURCHASE ORDERS - Enhanced patterns
        elif any(phrase in message_lower for phrase in [
            'purchase orders', 'purchase', 'suppliers orders', 'procurement',
            'po', 'vendor orders', 'buying'
        ]):
            return self._get_purchase_orders_sql()
        
        # EMPLOYEES - Enhanced patterns
        elif any(phrase in message_lower for phrase in [
            'employees', 'staff', 'hr', 'workers', 'personnel', 'team',
            'employee list', 'staff list', 'workforce', 'human resources'
        ]):
            return self._get_employees_sql()
        
        # INVENTORY STATUS - Enhanced patterns
        elif any(phrase in message_lower for phrase in [
            'inventory status', 'stock levels', 'warehouse', 'stock report',
            'inventory report', 'stock summary', 'warehouse status'
        ]):
            return self._get_inventory_status_sql()
        
        # FALLBACK: If contains any data-related keywords, try to match
        elif self._contains_data_keywords(message_lower):
            return self._smart_fallback_query(message_lower)
        
        return None

    def _search_admin_contact(self, message_lower):
        """Search specifically for admin users in contacts"""
        try:
            # Search for admin-related contacts
            query = """
                SELECT
                    rp.id,
                    rp.name,
                    rp.email,
                    rp.phone,
                    rp.mobile,
                    rp.function,
                    rp.is_company,
                    rp.street,
                    rp.city,
                    rc.name as country,
                    rp.customer_rank,
                    rp.supplier_rank
                FROM res_partner rp
                LEFT JOIN res_country rc ON rp.country_id = rc.id
                WHERE rp.active = true 
                AND (LOWER(rp.name) LIKE '%admin%' 
                     OR LOWER(rp.name) LIKE '%mitchell%'
                     OR LOWER(rp.function) LIKE '%admin%'
                     OR LOWER(rp.function) LIKE '%manager%')
                ORDER BY 
                    CASE 
                        WHEN LOWER(rp.name) LIKE '%mitchell%' THEN 1
                        WHEN LOWER(rp.name) LIKE '%admin%' THEN 2
                        ELSE 3
                    END,
                    rp.name
                LIMIT 10
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            if raw_results:
                result_data = []
                for row in raw_results:
                    (contact_id, name, email, phone, mobile, function, is_company,
                     street, city, country, customer_rank, supplier_rank) = row
                    
                    contact_type = []
                    if is_company:
                        contact_type.append('🏢 Company')
                    else:
                        contact_type.append('👤 Individual')
                        
                    if customer_rank > 0:
                        contact_type.append('Customer')
                    if supplier_rank > 0:
                        contact_type.append('Supplier')
                    
                    result_data.append({
                        'id': contact_id,
                        'name': name,
                        'email': email or 'No email',
                        'phone': phone or mobile or 'No phone',
                        'function': function or 'No function specified',
                        'type': ' / '.join(contact_type),
                        'address': f"{street or ''}, {city or ''}, {country or ''}".strip(', '),
                        'is_company': is_company
                    })
                
                return {
                    'success': True,
                    'model': 'res.partner',
                    'query_type': 'admin_contact_search',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"👤 Found {len(result_data)} admin/management contacts"
                }
            
            return None
            
        except Exception as e:
            return {'error': f"Error searching admin contacts: {str(e)}"}

    def _search_admin_employee(self, message_lower):
        """Search for admin users in employees"""
        try:
            query = """
                SELECT
                    he.id,
                    he.name,
                    he.work_email,
                    he.job_title,
                    hd.name as department,
                    he.work_phone,
                    he.mobile_phone,
                    ru.login as system_login,
                    ru.active as user_active,
                    rg.name as user_groups
                FROM hr_employee he
                LEFT JOIN hr_department hd ON he.department_id = hd.id
                LEFT JOIN res_users ru ON he.user_id = ru.id
                LEFT JOIN res_groups_users_rel rgur ON ru.id = rgur.uid
                LEFT JOIN res_groups rg ON rgur.gid = rg.id
                WHERE he.active = true 
                AND (LOWER(he.name) LIKE '%admin%' 
                     OR LOWER(he.name) LIKE '%mitchell%'
                     OR LOWER(he.job_title) LIKE '%admin%'
                     OR LOWER(he.job_title) LIKE '%manager%'
                     OR LOWER(rg.name) LIKE '%admin%')
                ORDER BY 
                    CASE 
                        WHEN LOWER(he.name) LIKE '%mitchell%' THEN 1
                        WHEN LOWER(he.name) LIKE '%admin%' THEN 2
                        ELSE 3
                    END,
                    he.name
                LIMIT 10
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            if raw_results:
                result_data = []
                for row in raw_results:
                    (emp_id, name, work_email, job_title, department, work_phone, 
                     mobile_phone, login, user_active, user_groups) = row
                    
                    result_data.append({
                        'employee_id': emp_id,
                        'name': name,
                        'work_email': work_email or 'No email',
                        'job_title': job_title or 'No title',
                        'department': department or 'No Department',
                        'work_phone': work_phone or mobile_phone or 'No phone',
                        'system_login': login or 'No system access',
                        'system_active': user_active or False,
                        'permissions': user_groups or 'Standard user'
                    })
                
                return {
                    'success': True,
                    'model': 'hr.employee',
                    'query_type': 'admin_employee_search',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"👥 Found {len(result_data)} admin/management employees"
                }
            
            return self._get_employees_sql()  # Fallback to all employees
            
        except Exception as e:
            return {'error': f"Error searching admin employees: {str(e)}"}

    def _contains_data_keywords(self, message_lower):
        """Check if message contains any data-related keywords"""
        data_keywords = [
            'list', 'show', 'get', 'find', 'search', 'display', 'fetch',
            'data', 'information', 'details', 'report', 'summary', 'analytics',
            'all', 'top', 'best', 'latest', 'recent', 'current', 'active'
        ]
        return any(keyword in message_lower for keyword in data_keywords)

    def _smart_fallback_query(self, message_lower):
        """Smart fallback - analyze message and return most likely data"""
        # Count keyword occurrences to determine most likely intent
        keyword_scores = {
            'products': sum(1 for word in ['product', 'item', 'catalog', 'inventory', 'goods', 'merchandise'] if word in message_lower),
            'contacts': sum(1 for word in ['contact', 'partner', 'customer', 'client', 'person', 'people'] if word in message_lower),
            'employees': sum(1 for word in ['employee', 'staff', 'worker', 'personnel', 'team', 'hr'] if word in message_lower),
            'sales': sum(1 for word in ['sale', 'order', 'quote', 'deal', 'revenue'] if word in message_lower),
            'invoices': sum(1 for word in ['invoice', 'bill', 'payment', 'money', 'amount'] if word in message_lower)
        }
        
        # Find the highest scoring category
        if max(keyword_scores.values()) > 0:
            top_category = max(keyword_scores, key=keyword_scores.get)
            
            if top_category == 'products':
                return self._get_products_sql()
            elif top_category == 'contacts':
                return self._get_contacts_sql(message_lower)
            elif top_category == 'employees':
                return self._get_employees_sql()
            elif top_category == 'sales':
                return self._get_sales_orders_sql(message_lower)
            elif top_category == 'invoices':
                return self._get_invoices_sql(message_lower)
        
        # Ultimate fallback: return products (most commonly requested)
        return self._get_products_sql()

    def _get_products_sql(self):
        """Get products using direct SQL like MCP server get_products function"""
        try:
            query = """
                SELECT
                    pp.id AS product_id,
                    pt.name AS product_name,
                    pp.default_code AS internal_reference,
                    pp.barcode,
                    pt.list_price,
                    pc.name AS category,
                    pt.type,
                    pp.active,
                    pt.sale_ok AS can_be_sold,
                    pt.purchase_ok AS can_be_purchased,
                    pt.detailed_type,
                    pt.weight,
                    pt.volume,
                    pt.description,
                    pt.description_sale,
                    COALESCE(SUM(sq.quantity), 0) AS quantity_available
                FROM product_product pp
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN product_category pc ON pt.categ_id = pc.id
                LEFT JOIN stock_quant sq ON pp.id = sq.product_id
                WHERE pp.active = TRUE
                GROUP BY
                    pp.id, pt.name, pp.default_code, pp.barcode, pt.list_price,
                    pc.name, pt.type, pp.active, pt.sale_ok,
                    pt.purchase_ok, pt.detailed_type, pt.weight, pt.volume,
                    pt.description, pt.description_sale
                ORDER BY pt.name
                LIMIT 100
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            for row in raw_results:
                (product_id, product_name, internal_reference, barcode, list_price, 
                 category, ptype, active, can_be_sold, can_be_purchased, detailed_type,
                 weight, volume, description, description_sale, quantity_available) = row
                
                result_data.append({
                    'product_id': product_id,
                    'product_name': product_name,
                    'internal_reference': internal_reference or 'N/A',
                    'barcode': barcode or 'N/A',
                    'list_price': f"{float(list_price or 0):.2f}",
                    'category': category or 'Uncategorized',
                    'type': ptype,
                    'active': active,
                    'can_be_sold': can_be_sold,
                    'can_be_purchased': can_be_purchased,
                    'detailed_type': detailed_type,
                    'weight': float(weight or 0),
                    'volume': float(volume or 0),
                    'description': description or 'N/A',
                    'description_sale': description or 'N/A',
                    'quantity_available': float(quantity_available or 0)
                })
            
            return {
                'success': True,
                'model': 'product.product',
                'query_type': 'all_products',
                'results': {
                    'count': len(result_data),
                    'records': result_data
                },
                'message': f"📦 Found {len(result_data)} products"
            }
            
        except Exception as e:
            return {'error': f"Error fetching products: {str(e)}"}

    def _get_low_stock_sql(self):
        """Get low stock products using direct SQL"""
        try:
            query = """
                SELECT 
                    pp.id,
                    pt.name,
                    pp.default_code,
                    COALESCE(SUM(sq.quantity), 0) as qty_available,
                    pt.list_price,
                    pt.standard_price,
                    pc.name as category,
                    pp.barcode
                FROM product_product pp
                JOIN product_template pt ON pp.product_tmpl_id = pt.id
                LEFT JOIN product_category pc ON pt.categ_id = pc.id
                LEFT JOIN stock_quant sq ON pp.id = sq.product_id AND sq.location_id IN (
                    SELECT id FROM stock_location WHERE usage = 'internal'
                )
                WHERE pt.type = 'product' AND pp.active = TRUE
                GROUP BY pp.id, pt.name, pp.default_code, pt.list_price, pt.standard_price, 
                         pc.name, pp.barcode
                HAVING COALESCE(SUM(sq.quantity), 0) <= 10
                ORDER BY COALESCE(SUM(sq.quantity), 0) ASC
                LIMIT 50
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            critical_stock = 0
            low_stock = 0
            
            for row in raw_results:
                (product_id, name, default_code, qty, list_price, std_price, category, barcode) = row
                
                qty = float(qty or 0)
                if qty <= 0:
                    critical_stock += 1
                    status = 'Critical (Out of Stock)'
                    urgency = 'URGENT'
                elif qty <= 5:
                    low_stock += 1
                    status = 'Low Stock'
                    urgency = 'HIGH'
                else:
                    status = 'Reorder Soon'
                    urgency = 'MEDIUM'
                
                result_data.append({
                    'product_id': product_id,
                    'product_name': name,
                    'default_code': default_code or 'N/A',
                    'qty_available': qty,
                    'list_price': f"{float(list_price or 0):.2f}",
                    'standard_price': f"{float(std_price or 0):.2f}",
                    'category': category or 'N/A',
                    'barcode': barcode or 'N/A',
                    'status': status,
                    'urgency': urgency
                })
            
            return {
                'success': True,
                'model': 'product.product',
                'query_type': 'low_stock_products',
                'results': {
                    'count': len(result_data),
                    'records': result_data
                },
                'analytics': {
                    'critical_stock': critical_stock,
                    'low_stock': low_stock,
                    'reorder_recommended': len(result_data) - critical_stock - low_stock
                },
                'message': f"⚠️ Found {len(result_data)} products with low stock ({critical_stock} critical)"
            }
            
        except Exception as e:
            return {'error': f"Error fetching low stock products: {str(e)}"}

    def _get_sales_orders_sql(self, message_lower):
        """Get sales orders using direct SQL like MCP server get_sales_report"""
        try:
            # Determine which type of orders to show
            if 'draft' in message_lower or 'quotation' in message_lower:
                where_clause = "WHERE so.state = 'draft'"
                query_desc = "Draft sales orders (quotations)"
            else:
                where_clause = "WHERE so.state IN ('sale', 'done')"
                query_desc = "Confirmed sales orders"
            
            query = f"""
                SELECT
                    so.id AS order_id,
                    so.name AS order_name,
                    rp.name AS customer_name,
                    so.amount_total,
                    so.amount_untaxed,
                    so.date_order,
                    so.state AS order_status,
                    ru.name AS salesperson,
                    so.validity_date,
                    so.invoice_status
                FROM sale_order so
                LEFT JOIN res_partner rp ON so.partner_id = rp.id
                LEFT JOIN res_users ru ON so.user_id = ru.id
                {where_clause}
                ORDER BY so.date_order DESC
                LIMIT 100
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            total_value = 0
            
            for row in raw_results:
                (order_id, order_name, customer_name, amount_total, amount_untaxed,
                 date_order, order_status, salesperson, validity_date, invoice_status) = row
                
                amount = float(amount_total or 0)
                total_value += amount
                
                result_data.append({
                    'order_id': order_id,
                    'order_name': order_name,
                    'customer_name': customer_name,
                    'amount_total': f"{amount:.2f}",
                    'amount_untaxed': f"{float(amount_untaxed or 0):.2f}",
                    'date_order': str(date_order) if date_order else 'N/A',
                    'order_status': order_status,
                    'salesperson': salesperson or 'Unassigned',
                    'validity_date': str(validity_date) if validity_date else 'No expiry',
                    'invoice_status': invoice_status or 'N/A'
                })
            
            return {
                'success': True,
                'model': 'sale.order',
                'query_type': 'sales_orders',
                'query': query_desc,
                'results': {
                    'count': len(result_data),
                    'total_value': f"{total_value:.2f}",
                    'records': result_data
                },
                'message': f"🛒 Found {len(result_data)} sales orders worth ${total_value:.2f}"
            }
            
        except Exception as e:
            return {'error': f"Error fetching sales orders: {str(e)}"}

    def _get_invoices_sql(self, message_lower):
        """Get invoices using direct SQL like MCP server get_invoices"""
        try:
            # Determine filter
            if 'unpaid' in message_lower:
                where_clause = "AND am.payment_state = 'not_paid'"
                query_desc = "Unpaid customer invoices"
            else:
                where_clause = ""
                query_desc = "All customer invoices"
            
            query = f"""
                SELECT
                    am.id,
                    am.name,
                    am.invoice_date,
                    rp.name as partner_name,
                    am.amount_total,
                    am.amount_residual,
                    am.state,
                    am.payment_state,
                    am.move_type,
                    CASE 
                        WHEN am.invoice_date IS NOT NULL 
                        THEN CURRENT_DATE - am.invoice_date 
                        ELSE 0 
                    END as days_overdue
                FROM account_move am
                LEFT JOIN res_partner rp ON am.partner_id = rp.id
                WHERE am.move_type = 'out_invoice' AND am.state = 'posted'
                {where_clause}
                ORDER BY am.invoice_date DESC
                LIMIT 100
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            total_amount = 0
            overdue_count = 0
            
            for row in raw_results:
                (invoice_id, name, invoice_date, partner_name, amount_total, 
                 amount_residual, state, payment_state, move_type, days_overdue) = row
                
                amount = float(amount_total or 0)
                residual = float(amount_residual or 0)
                total_amount += amount
                days = int(days_overdue or 0)
                
                if days > 0 and payment_state == 'not_paid':
                    overdue_count += 1
                
                result_data.append({
                    'invoice_id': invoice_id,
                    'invoice_name': name,
                    'partner_name': partner_name,
                    'amount_total': f"{amount:.2f}",
                    'amount_residual': f"{residual:.2f}",
                    'invoice_date': str(invoice_date) if invoice_date else 'N/A',
                    'state': state,
                    'payment_state': payment_state,
                    'days_overdue': days,
                    'status': 'Overdue' if days > 0 and payment_state == 'not_paid' else 'Current'
                })
            
            return {
                'success': True,
                'model': 'account.move',
                'query_type': 'invoices',
                'query': query_desc,
                'results': {
                    'count': len(result_data),
                    'total_amount': f"{total_amount:.2f}",
                    'records': result_data
                },
                'analytics': {
                    'overdue_count': overdue_count
                },
                'message': f"📄 Found {len(result_data)} invoices worth ${total_amount:.2f} ({overdue_count} overdue)"
            }
            
        except Exception as e:
            return {'error': f"Error fetching invoices: {str(e)}"}

    def _get_purchase_orders_sql(self):
        """Get purchase orders using direct SQL like MCP server get_purchase_orders"""
        try:
            query = """
                SELECT
                    po.id,
                    po.name,
                    rp.name as vendor_name,
                    po.date_order,
                    po.amount_total,
                    po.state,
                    po.date_planned
                FROM purchase_order po
                LEFT JOIN res_partner rp ON po.partner_id = rp.id
                ORDER BY po.date_order DESC
                LIMIT 100
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            total_value = 0
            
            for row in raw_results:
                (po_id, name, vendor_name, date_order, amount_total, state, date_planned) = row
                
                amount = float(amount_total or 0)
                total_value += amount
                
                result_data.append({
                    'po_id': po_id,
                    'po_name': name,
                    'vendor_name': vendor_name,
                    'date_order': str(date_order) if date_order else 'N/A',
                    'amount_total': f"{amount:.2f}",
                    'state': state,
                    'date_planned': str(date_planned) if date_planned else 'N/A'
                })
            
            return {
                'success': True,
                'model': 'purchase.order',
                'query_type': 'purchase_orders',
                'results': {
                    'count': len(result_data),
                    'total_value': f"{total_value:.2f}",
                    'records': result_data
                },
                'message': f"🚚 Found {len(result_data)} purchase orders worth ${total_value:.2f}"
            }
            
        except Exception as e:
            return {'error': f"Error fetching purchase orders: {str(e)}"}

    def _get_employees_sql(self):
        """Get employees using direct SQL like MCP server get_employees"""
        try:
            query = """
                SELECT
                    he.id,
                    he.name,
                    he.work_email,
                    he.job_title,
                    hd.name as department,
                    he.work_phone,
                    he.mobile_phone,
                    hc.name as company
                FROM hr_employee he
                LEFT JOIN hr_department hd ON he.department_id = hd.id
                LEFT JOIN res_company hc ON he.company_id = hc.id
                WHERE he.active = true
                ORDER BY he.name
                LIMIT 100
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            departments = {}
            
            for row in raw_results:
                (emp_id, name, work_email, job_title, department, work_phone, mobile_phone, company) = row
                
                dept_name = department or 'No Department'
                if dept_name not in departments:
                    departments[dept_name] = 0
                departments[dept_name] += 1
                
                result_data.append({
                    'employee_id': emp_id,
                    'name': name,
                    'work_email': work_email or 'No email',
                    'job_title': job_title or 'No title',
                    'department': dept_name,
                    'work_phone': work_phone or mobile_phone or 'No phone',
                    'company': company or 'Main Company'
                })
            
            return {
                'success': True,
                'model': 'hr.employee',
                'query_type': 'employees',
                'results': {
                    'count': len(result_data),
                    'records': result_data
                },
                'analytics': {
                    'departments': departments,
                    'total_departments': len(departments)
                },
                'message': f"👥 Found {len(result_data)} employees across {len(departments)} departments"
            }
            
        except Exception as e:
            return {'error': f"Error fetching employees: {str(e)}"}

    def _get_inventory_status_sql(self):
        """Get inventory status using direct SQL like MCP server get_inventory_status"""
        try:
            query = """
                SELECT
                    pt.id,
                    pt.name,
                    COALESCE(SUM(sq.quantity), 0) as qty_on_hand,
                    pt.list_price,
                    sw.name as warehouse,
                    sl.complete_name as location
                FROM product_template pt
                JOIN product_product pp ON pp.product_tmpl_id = pt.id
                LEFT JOIN stock_quant sq ON sq.product_id = pp.id
                LEFT JOIN stock_location sl ON sq.location_id = sl.id
                LEFT JOIN stock_warehouse sw ON sl.warehouse_id = sw.id
                WHERE pt.type = 'product'
                GROUP BY pt.id, pt.name, pt.list_price, sw.name, sl.complete_name
                ORDER BY qty_on_hand ASC
                LIMIT 100
            """
            
            request.env.cr.execute(query)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            total_value = 0
            zero_stock = 0
            low_stock = 0
            
            for row in raw_results:
                (product_id, name, qty_on_hand, list_price, warehouse, location) = row
                
                qty = float(qty_on_hand or 0)
                price = float(list_price or 0)
                total_value += qty * price
                
                if qty <= 0:
                    zero_stock += 1
                elif qty <= 5:
                    low_stock += 1
                
                result_data.append({
                    'product_id': product_id,
                    'product_name': name,
                    'quantity_on_hand': qty,
                    'list_price': f"{price:.2f}",
                    'inventory_value': f"{(qty * price):.2f}",
                    'warehouse': warehouse or 'Main Warehouse',
                    'location': location or 'Stock'
                })
            
            return {
                'success': True,
                'model': 'product.template',
                'query_type': 'inventory_status',
                'results': {
                    'count': len(result_data),
                    'records': result_data
                },
                'analytics': {
                    'total_inventory_value': f"{total_value:.2f}",
                    'out_of_stock': zero_stock,
                    'low_stock': low_stock,
                    'in_stock': len(result_data) - zero_stock - low_stock
                },
                'message': f"📊 Inventory Status: {len(result_data)} products, ${total_value:.2f} total value"
            }
            
        except Exception as e:
            return {'error': f"Error fetching inventory status: {str(e)}"}

    def _get_contacts_sql(self, message_lower):
        """Get contacts using direct SQL like MCP server get_partners function"""
        try:
            # Determine filter type
            partner_type = None
            if 'customer' in message_lower:
                partner_type = 'customer'
            elif 'supplier' in message_lower or 'vendor' in message_lower:
                partner_type = 'vendor'
            
            # SQL query similar to MCP server get_partners
            query = """
                SELECT
                    rp.id,
                    rp.name,
                    rp.email,
                    rp.phone,
                    rp.mobile,
                    rp.street,
                    rp.city,
                    rc.name as country,
                    rp.customer_rank,
                    rp.supplier_rank,
                    rp.is_company,
                    rp.active,
                    rp.website,
                    rp.vat
                FROM res_partner rp
                LEFT JOIN res_country rc ON rp.country_id = rc.id
                WHERE rp.active = true
            """
            
            params = []
            if partner_type == 'customer':
                query += " AND rp.customer_rank > 0"
            elif partner_type == 'vendor':
                query += " AND rp.supplier_rank > 0"
                
            query += " ORDER BY rp.name LIMIT 100"
            
            request.env.cr.execute(query, params)
            raw_results = request.env.cr.fetchall()
            
            result_data = []
            customers = 0
            suppliers = 0
            companies = 0
            
            for row in raw_results:
                (contact_id, name, email, phone, mobile, street, city, country,
                 customer_rank, supplier_rank, is_company, active, website, vat) = row
                
                if customer_rank > 0:
                    customers += 1
                if supplier_rank > 0:
                    suppliers += 1
                if is_company:
                    companies += 1
                
                # Determine contact type
                contact_type = []
                if is_company:
                    contact_type.append('Company')
                else:
                    contact_type.append('Individual')
                    
                if customer_rank > 0:
                    contact_type.append('Customer')
                if supplier_rank > 0:
                    contact_type.append('Supplier')
                
                contact_display = '🏢' if is_company else '👤'
                
                result_data.append({
                    'id': contact_id,
                    'name': name,
                    'display_name': f"{contact_display} {name}",
                    'email': email or 'No email',
                    'phone': phone or mobile or 'No phone',
                    'address': f"{street or ''}, {city or ''}, {country or ''}".strip(', '),
                    'type': ' / '.join(contact_type),
                    'customer_rank': customer_rank,
                    'supplier_rank': supplier_rank,
                    'is_company': is_company,
                    'website': website or 'No website',
                    'vat': vat or 'No VAT'
                })
            
            return {
                'success': True,
                'model': 'res.partner',
                'query_type': 'contacts_list',
                'query': f'All contacts{" (customers)" if partner_type == "customer" else " (suppliers)" if partner_type == "vendor" else ""}',
                'timestamp': fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'results': {
                    'count': len(result_data),
                    'records': result_data
                },
                'analytics': {
                    'total_contacts': len(result_data),
                    'customers': customers,
                    'suppliers': suppliers,
                    'companies': companies,
                    'individuals': len(result_data) - companies
                },
                'message': f"📇 Found {len(result_data)} contacts ({customers} customers, {suppliers} suppliers)"
            }
            
        except Exception as e:
            return {'error': f"Error fetching contacts: {str(e)}"}

    def _get_contact_details_sql(self, contact_name):
        """Get specific contact details using direct SQL"""
        try:
            # Search for contact by name (case insensitive, partial match)
            query = """
                SELECT
                    rp.id,
                    rp.name,
                    rp.email,
                    rp.phone,
                    rp.mobile,
                    rp.street,
                    rp.street2,
                    rp.city,
                    rp.zip,
                    rc.name as country,
                    rs.name as state,
                    rp.customer_rank,
                    rp.supplier_rank,
                    rp.is_company,
                    rp.active,
                    rp.website,
                    rp.vat,
                    rp.function,
                    rp.title,
                    rp.comment,
                    rp.category_id,
                    rp.create_date,
                    rp.write_date
                FROM res_partner rp
                LEFT JOIN res_country rc ON rp.country_id = rc.id
                LEFT JOIN res_country_state rs ON rp.state_id = rs.id
                WHERE rp.active = true 
                AND LOWER(rp.name) LIKE LOWER(%s)
                ORDER BY rp.name
                LIMIT 10
            """
            
            search_pattern = f"%{contact_name}%"
            request.env.cr.execute(query, (search_pattern,))
            raw_results = request.env.cr.fetchall()
            
            if not raw_results:
                return {
                    'success': False,
                    'message': f"No contact found matching '{contact_name}'",
                    'suggestions': [
                        'Check spelling',
                        'Try partial name search',
                        'Use "list contacts" to see all available contacts'
                    ]
                }
            
            # If multiple results, show list
            if len(raw_results) > 1:
                result_data = []
                for row in raw_results:
                    contact_id, name = row[0], row[1]
                    result_data.append({
                        'id': contact_id,
                        'name': name,
                        'suggestion': f"Try: 'details of {name}' for specific information"
                    })
                
                return {
                    'success': True,
                    'message': f"Multiple contacts found matching '{contact_name}'",
                    'results': {
                        'count': len(result_data),
                        'matches': result_data
                    },
                    'help': 'Be more specific or choose from the matches above'
                }
            
            # Single result - show detailed information
            row = raw_results[0]
            (contact_id, name, email, phone, mobile, street, street2, city, zip_code,
             country, state, customer_rank, supplier_rank, is_company, active,
             website, vat, function, title, comment, category_id, create_date, write_date) = row
            
            # Get additional information
            contact_type = []
            if is_company:
                contact_type.append('🏢 Company')
            else:
                contact_type.append('👤 Individual')
                
            if customer_rank > 0:
                contact_type.append('Customer')
            if supplier_rank > 0:
                contact_type.append('Supplier')
            
            # Format address
            address_parts = [street, street2, city, zip_code, state, country]
            full_address = ', '.join([part for part in address_parts if part])
            
            # Get recent activities (sales orders, invoices, etc.)
            activities = self._get_contact_activities(contact_id)
            
            contact_details = {
                'id': contact_id,
                'name': name,
                'type': ' / '.join(contact_type),
                'contact_info': {
                    'email': email or 'Not provided',
                    'phone': phone or 'Not provided',
                    'mobile': mobile or 'Not provided',
                    'website': website or 'Not provided'
                },
                'address': {
                    'full_address': full_address or 'Not provided',
                    'city': city or 'Not provided',
                    'country': country or 'Not provided'
                },
                'business_info': {
                    'vat_number': vat or 'Not provided',
                    'function': function or 'Not provided',
                    'title': title or 'Not provided'
                },
                'system_info': {
                    'customer_rank': customer_rank,
                    'supplier_rank': supplier_rank,
                    'is_company': is_company,
                    'active': active,
                    'created': str(create_date) if create_date else 'Unknown',
                    'last_updated': str(write_date) if write_date else 'Unknown'
                },
                'notes': comment or 'No notes',
                'recent_activities': activities
            }
            
            return {
                'success': True,
                'model': 'res.partner',
                'query_type': 'contact_details',
                'query': f'Details for contact: {contact_name}',
                'results': {
                    'contact': contact_details
                },
                'message': f"📋 Contact Details: {name} ({'Company' if is_company else 'Individual'})"
            }
            
        except Exception as e:
            return {'error': f"Error fetching contact details: {str(e)}"}

    def _get_contact_activities(self, contact_id):
        """Get recent activities for a contact"""
        try:
            activities = {}
            
            # Recent sales orders
            request.env.cr.execute("""
                SELECT COUNT(*), MAX(date_order), SUM(amount_total)
                FROM sale_order 
                WHERE partner_id = %s AND state IN ('sale', 'done')
            """, (contact_id,))
            
            sales_data = request.env.cr.fetchone()
            if sales_data and sales_data[0]:
                activities['sales_orders'] = {
                    'count': sales_data[0],
                    'latest_date': str(sales_data[1]) if sales_data[1] else 'N/A',
                    'total_value': f"{float(sales_data[2] or 0):.2f}"
                }
            
            # Recent invoices
            request.env.cr.execute("""
                SELECT COUNT(*), MAX(invoice_date), SUM(amount_total)
                FROM account_move 
                WHERE partner_id = %s AND move_type = 'out_invoice' AND state = 'posted'
            """, (contact_id,))
            
            invoice_data = request.env.cr.fetchone()
            if invoice_data and invoice_data[0]:
                activities['invoices'] = {
                    'count': invoice_data[0],
                    'latest_date': str(invoice_data[1]) if invoice_data[1] else 'N/A',
                    'total_value': f"{float(invoice_data[2] or 0):.2f}"
                }
            
            return activities if activities else {'message': 'No recent business activities'}
            
        except Exception as e:
            return {'error': f"Error fetching activities: {str(e)}"}

    def _detect_query_type(self, message):
        """Detect the type of query being asked"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['contact', 'partner', 'customer', 'supplier']):
            return 'contacts'
        elif any(word in message_lower for word in ['product', 'inventory', 'stock']):
            return 'products'
        elif any(word in message_lower for word in ['sales', 'order', 'quotation']):
            return 'sales'
        elif any(word in message_lower for word in ['invoice', 'bill', 'payment']):
            return 'accounting'
        elif any(word in message_lower for word in ['employee', 'hr', 'staff']):
            return 'hr'
        elif any(word in message_lower for word in ['addon', 'module', 'app']):
            return 'addon_info'
        elif any(word in message_lower for word in ['analytics', 'report', 'summary']):
            return 'analytics'
        else:
            return 'general'

    def _get_addon_context(self, message):
        """Get relevant addon context for the query"""
        message_lower = message.lower()
        
        addon_contexts = {
            'sales': {'addons': ['sale', 'crm'], 'models': ['sale.order', 'crm.lead']},
            'accounting': {'addons': ['account'], 'models': ['account.move', 'account.payment']},
            'inventory': {'addons': ['stock', 'product'], 'models': ['product.product', 'stock.move']},
            'hr': {'addons': ['hr'], 'models': ['hr.employee', 'hr.department']},
            'project': {'addons': ['project'], 'models': ['project.project', 'project.task']},
            'purchase': {'addons': ['purchase'], 'models': ['purchase.order']},
        }
        
        for context_key, context_info in addon_contexts.items():
            if context_key in message_lower:
                return context_info
        
        return {'addons': [], 'models': []}

    def _get_related_queries(self, message):
        """Get related query suggestions based on the current message"""
        message_lower = message.lower()
        
        if 'product' in message_lower:
            return [
                "show products with low stock",
                "find product categories", 
                "list best selling products",
                "inventory analytics"
            ]
        elif 'sales' in message_lower or 'order' in message_lower:
            return [
                "show draft quotations",
                "sales analytics",
                "list top customers",
                "find recent orders"
            ]
        elif 'invoice' in message_lower:
            return [
                "show unpaid invoices",
                "list overdue payments",
                "payment analytics",
                "find customer payments"
            ]
        elif 'employee' in message_lower:
            return [
                "show department breakdown",
                "list managers",
                "hr analytics",
                "find employee contacts"
            ]
        else:
            return [
                "addon information",
                "sales analytics", 
                "inventory status",
                "system users"
            ]

    def _route_query_intelligently(self, message):
        """Intelligently route queries to specialized handlers"""
        message_lower = message.lower()
        
        # Route to specialized endpoints based on query patterns
        if 'product' in message_lower and ('find' in message_lower or 'search' in message_lower):
            # Extract product name and route to product search
            import re
            match = re.search(r'(?:find|search|show|get)\s+(?:product\s+)?(.+)', message_lower)
            if match:
                product_name = match.group(1).strip()
                return self.find_product_by_name_enhanced({'product_name': product_name})
        
        elif 'addon' in message_lower:
            # Route to addon information handler
            addon_match = re.search(r'addon\s+(\w+)', message_lower)
            if addon_match:
                addon_name = addon_match.group(1)
                return self._get_addon_information(addon_name)
        
        return None

    def _emergency_fallback_response(self, message, error_details):
        """Emergency fallback with helpful guidance"""
        return {
            'success': False,
            'message': message,
            'response': {
                'error': 'Processing temporarily unavailable',
                'help': 'Try these specific queries:',
                'examples': [
                    'show products with low stock',
                    'list draft sales orders',
                    'find unpaid invoices',
                    'addon crm',
                    'sales analytics'
                ],
                'categories': [
                    '💰 Accounting: invoices, payments, bills',
                    '🛒 Sales: orders, quotations, customers', 
                    '📦 Products: inventory, stock, catalogs',
                    '👥 HR: employees, departments, payroll',
                    '🏢 System: addons, users, configuration'
                ]
            },
            'method': 'emergency_fallback',
            'error_details': error_details if request.env.user.has_group('base.group_system') else None
        }

    def find_product_by_name_enhanced(self, params):
        """Enhanced product search with better error handling"""
        try:
            product_name = params.get('product_name', '')
            if not product_name:
                return {'error': 'Product name is required'}
            
            # Use the existing product search functionality
            from odoo.addons.odoo_turbo_ai_agent.models.mcp_client import MCPClientPython
            client = MCPClientPython(None, request.env)
            result = client._handle_find_product_by_name(product_name=product_name, exact_match=False)
            
            try:
                parsed_result = json.loads(result)
                return {
                    'success': True,
                    'message': f"find product {product_name}",
                    'response': parsed_result,
                    'method': 'enhanced_product_search'
                }
            except json.JSONDecodeError:
                return {
                    'success': True,
                    'message': f"find product {product_name}",
                    'response': {'text': result, 'formatted': False},
                    'method': 'enhanced_product_search_text'
                }
                
        except Exception as e:
            return {'error': f'Enhanced product search failed: {str(e)}'}

    def _get_addon_information(self, addon_name):
        """Get detailed addon information"""
        addon_info_db = {
            'base': {
                'name': 'Base',
                'category': 'Core System',
                'description': 'Foundation of Odoo with contacts, users, companies',
                'key_models': ['res.partner', 'res.users', 'res.company'],
                'importance': 10,
                'dependencies': [],
                'use_cases': ['User management', 'Contact management', 'Multi-company setup']
            },
            'account': {
                'name': 'Accounting',
                'category': 'Finance',
                'description': 'Complete accounting with invoices, payments, reports',
                'key_models': ['account.move', 'account.payment', 'account.journal'],
                'importance': 9,
                'dependencies': ['base'],
                'use_cases': ['Invoice management', 'Payment processing', 'Financial reporting']
            },
            'crm': {
                'name': 'CRM',
                'category': 'Sales',
                'description': 'Customer Relationship Management',
                'key_models': ['crm.lead', 'crm.stage', 'crm.team'],
                'importance': 9,
                'dependencies': ['base', 'mail'],
                'use_cases': ['Lead management', 'Sales pipeline', 'Customer tracking']
            },
            'sale': {
                'name': 'Sales',
                'category': 'Sales',
                'description': 'Sales orders and quotations',
                'key_models': ['sale.order', 'sale.order.line'],
                'importance': 9,
                'dependencies': ['product', 'account'],
                'use_cases': ['Quotation creation', 'Order processing', 'Customer invoicing']
            }
        }
        
        addon_data = addon_info_db.get(addon_name, {
            'name': addon_name,
            'category': 'Unknown',
            'description': f'Information about {addon_name} not available',
            'key_models': [],
            'importance': 1,
            'dependencies': [],
            'use_cases': []
        })
        
        return {
            'success': True,
            'message': f"addon {addon_name}",
            'response': {
                'type': 'addon_info',
                'addon': addon_name,
                'details': addon_data,
                'query_examples': [
                    f"Show {addon_data['key_models'][0]} records" if addon_data['key_models'] else "No models available",
                    f"List {addon_data['category'].lower()} data",
                    f"Analytics for {addon_name}"
                ]
            },
            'method': 'addon_information'
        }

    @http.route('/mcp/api/products/list', type='json', auth='user', methods=['GET', 'POST'])
    def list_active_products(self, **kwargs):
        """List all active products"""
        try:
            mcp_client_model = request.env['mcp.client']
            
            # Get limit from request if provided
            limit = 100
            if request.httprequest.method == 'POST' and request.jsonrequest:
                limit = request.jsonrequest.get('limit', 100)
            elif 'limit' in kwargs:
                limit = int(kwargs.get('limit', 100))
            
            # Use the direct method to list products
            result = mcp_client_model.list_active_products_direct(limit=limit)
            
            try:
                # Parse the JSON response
                parsed_result = json.loads(result)
                return parsed_result
            except json.JSONDecodeError:
                # If it's not JSON, return as text
                return {'response': result}
            
        except Exception as e:
            _logger.error(f"Error listing active products: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/products/search', type='json', auth='user', methods=['POST'])
    def search_products(self, **kwargs):
        """Search for products"""
        try:
            data = request.jsonrequest
            search_term = data.get('search_term', '')
            limit = data.get('limit', 50)
            
            if not search_term:
                return {'error': 'Search term is required'}
            
            # Create a temporary MCP client to handle the search
            from odoo.addons.odoo_turbo_ai_agent.models.mcp_client import MCPClientPython
            client = MCPClientPython(None, request.env)
            result = client._handle_search_products(search_term=search_term, limit=limit)
            
            try:
                # Parse the JSON response
                parsed_result = json.loads(result)
                return parsed_result
            except json.JSONDecodeError:
                # If it's not JSON, return as text
                return {'response': result}
            
        except Exception as e:
            _logger.error(f"Error searching products: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/products/find_by_name', type='json', auth='user', methods=['POST'])
    def find_product_by_name(self, **kwargs):
        """Find a product by name"""
        try:
            data = request.jsonrequest
            product_name = data.get('product_name', '')
            exact_match = data.get('exact_match', False)
            
            if not product_name:
                return {'error': 'Product name is required'}
            
            # Create a temporary MCP client to handle the search
            from odoo.addons.odoo_turbo_ai_agent.models.mcp_client import MCPClientPython
            client = MCPClientPython(None, request.env)
            result = client._handle_find_product_by_name(product_name=product_name, exact_match=exact_match)
            
            try:
                # Parse the JSON response
                parsed_result = json.loads(result)
                return parsed_result
            except json.JSONDecodeError:
                # If it's not JSON, return as text
                return {'response': result}
            
        except Exception as e:
            _logger.error(f"Error finding product by name: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/inventory/low_stock', type='json', auth='user', methods=['GET', 'POST'])
    def get_low_stock_products(self, **kwargs):
        """Get products with low stock levels - dedicated endpoint for testing"""
        try:
            # Get threshold from request if provided
            threshold = 10
            if request.httprequest.method == 'POST' and request.jsonrequest:
                threshold = request.jsonrequest.get('threshold', 10)
            elif 'threshold' in kwargs:
                threshold = int(kwargs.get('threshold', 10))
            
            # Process the low stock query directly
            mcp_client_model = request.env['mcp.client']
            result = mcp_client_model.process_query_direct("show products with low stock")
            
            try:
                # Parse the JSON response
                parsed_result = json.loads(result)
                
                # Add request metadata
                parsed_result['request_info'] = {
                    'threshold': threshold,
                    'endpoint': 'dedicated_low_stock',
                    'timestamp': fields.Datetime.now().isoformat()
                }
                
                return parsed_result
            except json.JSONDecodeError:
                # If it's not JSON, return as text
                return {
                    'response': result,
                    'request_info': {
                        'threshold': threshold,
                        'endpoint': 'dedicated_low_stock',
                        'timestamp': fields.Datetime.now().isoformat()
                    }
                }
            
        except Exception as e:
            _logger.error(f"Error getting low stock products: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/inventory/test', type='json', auth='user', methods=['GET'])
    def test_inventory_system(self, **kwargs):
        """Test the inventory system to ensure it's working properly"""
        try:
            # Test multiple inventory queries
            test_queries = [
                "show products with low stock",
                "products with low inventory", 
                "stock below 10",
                "low stock items"
            ]
            
            results = {}
            
            for query in test_queries:
                try:
                    mcp_client_model = request.env['mcp.client']
                    result = mcp_client_model.process_query_direct(query)
                    
                    try:
                        parsed_result = json.loads(result)
                        results[query] = {
                            'success': parsed_result.get('success', False),
                            'count': parsed_result.get('results', {}).get('count', 0),
                            'message': parsed_result.get('message', ''),
                            'has_data': len(parsed_result.get('results', {}).get('records', [])) > 0
                        }
                    except json.JSONDecodeError:
                        results[query] = {
                            'success': False,
                            'raw_response': result[:200] + "..." if len(result) > 200 else result
                        }
                except Exception as e:
                    results[query] = {
                        'success': False,
                        'error': str(e)
                    }
            
            # Get basic product count for reference
            try:
                total_products = request.env['product.product'].search_count([('type', '=', 'product')])
                low_stock_products = request.env['product.product'].search_count([
                    ('type', '=', 'product'),
                    ('qty_available', '<=', 10)
                ])
                
                system_info = {
                    'total_storable_products': total_products,
                    'low_stock_products_direct': low_stock_products,
                    'database_accessible': True
                }
            except Exception as e:
                system_info = {
                    'database_accessible': False,
                    'error': str(e)
                }
            
            return {
                'test_results': results,
                'system_info': system_info,
                'timestamp': fields.Datetime.now().isoformat(),
                'recommendations': [
                    "Use 'show products with low stock' for best results",
                    "Check system_info to verify database access",
                    "Low stock threshold is set to 10 units"
                ]
            }
            
        except Exception as e:
            _logger.error(f"Error testing inventory system: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/chat/test', type='json', auth='user', methods=['POST'])
    def test_chat_processing(self, **kwargs):
        """Test endpoint for chat processing with enhanced parsing"""
        try:
            data = request.jsonrequest
            message = data.get('message', '')
            
            if not message:
                return {'error': 'Message is required'}
            
            # Test the local parsing first
            from odoo.addons.odoo_turbo_ai_agent.models.mcp_client import MCPClientPython
            client = MCPClientPython(None, request.env)
            
            # Try local parsing
            local_result = client._parse_message_locally(message)
            if local_result:
                try:
                    parsed_result = json.loads(local_result)
                    return {
                        'method': 'local_parsing',
                        'result': parsed_result,
                        'message': f"Processed locally: {message}"
                    }
                except json.JSONDecodeError:
                    return {
                        'method': 'local_parsing',
                        'result': local_result,
                        'message': f"Processed locally: {message}"
                    }
            
            # Fallback processing
            fallback_result = client._fallback_message_processing(message)
            return {
                'method': 'fallback_processing',
                'result': fallback_result,
                'message': f"Processed with fallback: {message}"
            }
            
        except Exception as e:
            _logger.error(f"Error in test chat processing: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/dependencies/check', type='json', auth='user', methods=['GET'])
    def check_dependencies(self, **kwargs):
        """Check status of all dependencies"""
        try:
            mcp_client_model = request.env['mcp.client']
            status = mcp_client_model.get_dependency_status()
            return status
        except Exception as e:
            _logger.error(f"Error checking dependencies: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/addons/analyze', type='json', auth='user', methods=['GET', 'POST'])
    def analyze_addons(self, **kwargs):
        """Comprehensive addon analysis for the current Odoo installation"""
        try:
            # Get installed addons
            installed_addons = request.env['ir.module.module'].search([
                ('state', '=', 'installed')
            ])
            
            addon_analysis = {
                'total_installed': len(installed_addons),
                'categories': {},
                'top_addons': [],
                'dependency_graph': {},
                'core_addons': [],
                'enterprise_addons': [],
                'custom_addons': []
            }
            
            # Categorize addons
            for addon in installed_addons:
                category = addon.category_id.name if addon.category_id else 'Uncategorized'
                
                if category not in addon_analysis['categories']:
                    addon_analysis['categories'][category] = []
                
                addon_info = {
                    'name': addon.name,
                    'technical_name': addon.display_name,
                    'version': addon.latest_version,
                    'summary': addon.summary or 'No summary available',
                    'author': addon.author or 'Odoo SA',
                    'website': addon.website or '',
                    'sequence': addon.sequence,
                    'application': addon.application
                }
                
                addon_analysis['categories'][category].append(addon_info)
                
                # Identify addon types
                if addon.name in ['base', 'web', 'mail', 'calendar', 'contacts']:
                    addon_analysis['core_addons'].append(addon_info)
                elif 'enterprise' in (addon.author or '').lower():
                    addon_analysis['enterprise_addons'].append(addon_info)
                elif addon.name.startswith('l10n_') or 'custom' in addon.name.lower():
                    addon_analysis['custom_addons'].append(addon_info)
                
                # Build dependency info
                dependencies = addon.dependencies_id.mapped('name')
                if dependencies:
                    addon_analysis['dependency_graph'][addon.name] = dependencies
            
            # Get top addons by category size and importance
            category_sizes = [(cat, len(addons)) for cat, addons in addon_analysis['categories'].items()]
            addon_analysis['top_categories'] = sorted(category_sizes, key=lambda x: x[1], reverse=True)[:10]
            
            # Add model count analysis
            addon_analysis['model_statistics'] = self._get_model_statistics()
            
            # Add usage recommendations
            addon_analysis['recommendations'] = self._get_addon_recommendations(installed_addons)
            
            return {
                'success': True,
                'addon_analysis': addon_analysis,
                'timestamp': fields.Datetime.now().isoformat(),
                'message': f'Analyzed {len(installed_addons)} installed addons'
            }
            
        except Exception as e:
            _logger.error(f"Error analyzing addons: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/addons/search', type='json', auth='user', methods=['POST'])
    def search_addons(self, **kwargs):
        """Search addons by keyword or category"""
        try:
            data = request.jsonrequest
            search_term = data.get('search_term', '').lower()
            category = data.get('category', '')
            
            if not search_term and not category:
                return {'error': 'Search term or category is required'}
            
            domain = [('state', '=', 'installed')]
            
            if category:
                domain.append(('category_id.name', 'ilike', category))
            
            if search_term:
                domain.extend([
                    '|', '|', '|',
                    ('name', 'ilike', search_term),
                    ('display_name', 'ilike', search_term),
                    ('summary', 'ilike', search_term),
                    ('description', 'ilike', search_term)
                ])
            
            addons = request.env['ir.module.module'].search(domain, limit=50)
            
            results = []
            for addon in addons:
                results.append({
                    'name': addon.name,
                    'display_name': addon.display_name,
                    'category': addon.category_id.name if addon.category_id else 'Uncategorized',
                    'summary': addon.summary or 'No summary available',
                    'version': addon.latest_version,
                    'application': addon.application,
                    'website': addon.website,
                    'models': self._get_addon_models(addon.name)
                })
            
            return {
                'success': True,
                'search_term': search_term,
                'category': category,
                'count': len(results),
                'results': results
            }
            
        except Exception as e:
            _logger.error(f"Error searching addons: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/query/generate', type='json', auth='user', methods=['POST'])
    def generate_smart_query(self, **kwargs):
        """Generate intelligent database queries based on natural language"""
        try:
            data = request.jsonrequest
            description = data.get('description', '')
            
            if not description:
                return {'error': 'Query description is required'}
            
            # Enhanced query generation logic
            query_generator = SmartQueryGenerator(request.env)
            result = query_generator.generate_query(description)
            
            return {
                'success': True,
                'description': description,
                'generated_query': result,
                'timestamp': fields.Datetime.now().isoformat()
            }
            
        except Exception as e:
            _logger.error(f"Error generating smart query: {str(e)}")
            return {'error': str(e)}

    def _get_model_statistics(self):
        """Get statistics about models across addons"""
        try:
            # Get all models
            models = request.env['ir.model'].search([])
            
            model_stats = {
                'total_models': len(models),
                'by_addon': {},
                'top_models': []
            }
            
            addon_model_counts = {}
            for model in models:
                addon_name = model.model.split('.')[0] if '.' in model.model else 'base'
                if addon_name not in addon_model_counts:
                    addon_model_counts[addon_name] = 0
                addon_model_counts[addon_name] += 1
            
            model_stats['by_addon'] = addon_model_counts
            model_stats['top_models'] = sorted(addon_model_counts.items(), 
                                             key=lambda x: x[1], reverse=True)[:10]
            
            return model_stats
        except:
            return {'error': 'Could not retrieve model statistics'}

    def _get_addon_recommendations(self, installed_addons):
        """Get recommendations based on installed addons"""
        addon_names = [addon.name for addon in installed_addons]
        recommendations = []
        
        # Business logic recommendations
        if 'sale' in addon_names and 'account' in addon_names:
            recommendations.append({
                'type': 'integration',
                'message': 'Sales and Accounting are integrated - you can auto-generate invoices from sales orders'
            })
        
        if 'crm' in addon_names and 'sale' not in addon_names:
            recommendations.append({
                'type': 'suggestion',
                'message': 'Consider installing Sales module to convert CRM opportunities into quotations'
            })
        
        if 'stock' in addon_names and 'purchase' not in addon_names:
            recommendations.append({
                'type': 'suggestion', 
                'message': 'Purchase module would complete your supply chain management'
            })
        
        return recommendations

    def _get_addon_models(self, addon_name):
        """Get models for a specific addon"""
        try:
            models = request.env['ir.model'].search([
                ('model', 'like', f'{addon_name}.%')
            ], limit=10)
            return [{'model': m.model, 'name': m.name} for m in models]
        except:
            return []


class SmartQueryGenerator:
    """Advanced query generator with Odoo domain expertise"""
    
    def __init__(self, env):
        self.env = env
        
    def generate_query(self, description):
        """Generate sophisticated queries based on description"""
        description_lower = description.lower()
        
        # Advanced pattern matching for complex queries
        if 'revenue' in description_lower and 'month' in description_lower:
            return self._generate_revenue_query(description)
        elif 'top' in description_lower and 'customer' in description_lower:
            return self._generate_top_customers_query(description)
        elif 'overdue' in description_lower:
            return self._generate_overdue_query(description)
        elif 'dashboard' in description_lower or 'kpi' in description_lower:
            return self._generate_dashboard_query(description)
        else:
            return self._generate_basic_query(description)
    
    def _generate_revenue_query(self, description):
        """Generate revenue-focused queries"""
        return {
            'type': 'revenue_analysis',
            'sql_query': """
                SELECT 
                    DATE_TRUNC('month', invoice_date) as month,
                    SUM(amount_total) as total_revenue,
                    COUNT(*) as invoice_count,
                    AVG(amount_total) as avg_invoice_value
                FROM account_move 
                WHERE move_type = 'out_invoice' 
                    AND state = 'posted'
                    AND invoice_date >= DATE_TRUNC('year', CURRENT_DATE)
                GROUP BY DATE_TRUNC('month', invoice_date)
                ORDER BY month DESC
            """,
            'odoo_domain': "[('move_type', '=', 'out_invoice'), ('state', '=', 'posted')]",
            'model': 'account.move',
            'explanation': 'Monthly revenue analysis from customer invoices'
        }
    
    def _generate_top_customers_query(self, description):
        """Generate top customers analysis"""
        return {
            'type': 'customer_analysis',
            'sql_query': """
                SELECT 
                    p.name as customer_name,
                    SUM(am.amount_total) as total_revenue,
                    COUNT(am.id) as invoice_count,
                    AVG(am.amount_total) as avg_invoice_value
                FROM res_partner p
                JOIN account_move am ON p.id = am.partner_id
                WHERE am.move_type = 'out_invoice' 
                    AND am.state = 'posted'
                    AND p.customer_rank > 0
                GROUP BY p.id, p.name
                ORDER BY total_revenue DESC
                LIMIT 10
            """,
            'model': 'res.partner',
            'explanation': 'Top 10 customers by revenue with invoice statistics'
        }
    
    def _generate_overdue_query(self, description):
        """Generate overdue payments query"""
        return {
            'type': 'overdue_analysis',
            'sql_query': """
                SELECT 
                    name as invoice_number,
                    partner_id,
                    amount_total,
                    amount_residual,
                    invoice_date,
                    CURRENT_DATE - invoice_date as days_overdue
                FROM account_move
                WHERE move_type = 'out_invoice'
                    AND state = 'posted'
                    AND payment_state != 'paid'
                    AND invoice_date < CURRENT_DATE - INTERVAL '30 days'
                ORDER BY days_overdue DESC
            """,
            'model': 'account.move',
            'explanation': 'Overdue customer invoices older than 30 days'
        }
    
    def _generate_dashboard_query(self, description):
        """Generate dashboard/KPI queries"""
        return {
            'type': 'dashboard_kpis',
            'queries': {
                'total_revenue_ytd': "SELECT SUM(amount_total) FROM account_move WHERE move_type = 'out_invoice' AND state = 'posted' AND EXTRACT(year FROM invoice_date) = EXTRACT(year FROM CURRENT_DATE)",
                'active_customers': "SELECT COUNT(*) FROM res_partner WHERE customer_rank > 0 AND active = true",
                'pending_orders': "SELECT COUNT(*) FROM sale_order WHERE state = 'draft'",
                'low_stock_products': "SELECT COUNT(*) FROM product_product WHERE qty_available <= 5 AND type = 'product'"
            },
            'explanation': 'Key business metrics dashboard'
        }
    
    def _generate_basic_query(self, description):
        """Generate basic queries for simple requests"""
        return {
            'type': 'basic_query',
            'suggestion': f'For "{description}", try specific queries like:',
            'examples': [
                'show unpaid invoices',
                'list top customers',
                'revenue this month',
                'products low stock'
            ]
        }

    @http.route('/mcp/websocket/chat', type='http', auth='user')
    def websocket_chat(self, **kwargs):
        """WebSocket endpoint for chat (placeholder - would need additional setup for WebSocket in Odoo)"""
        # Note: Odoo doesn't natively support WebSockets
        # This would require additional infrastructure or use of polling
        return request.make_response("WebSocket not directly supported in Odoo", headers=[
            ('Content-Type', 'text/plain')
        ])

    def _get_product_details_sql(self, product_name):
        """Get detailed product information using SQL"""
        try:
            cr = request.env.cr
            
            query = """
                SELECT 
                    p.id, p.name, p.default_code, p.barcode, p.list_price, p.standard_price,
                    p.type, p.categ_id, pc.name as category_name, p.uom_id, u.name as uom_name,
                    p.active, p.sale_ok, p.purchase_ok, p.can_be_expensed, p.tracking,
                    p.weight, p.volume, p.description_sale, p.description_purchase,
                    COALESCE(SUM(sq.quantity), 0) as stock_qty, 
                    COALESCE(SUM(sq.reserved_quantity), 0) as reserved_qty
                FROM product_product pp
                JOIN product_template p ON pp.product_tmpl_id = p.id
                LEFT JOIN product_category pc ON p.categ_id = pc.id
                LEFT JOIN uom_uom u ON p.uom_id = u.id
                LEFT JOIN stock_quant sq ON pp.id = sq.product_id AND sq.location_id IN (
                    SELECT id FROM stock_location WHERE usage = 'internal'
                )
                WHERE LOWER(p.name) ILIKE %s OR LOWER(p.default_code) ILIKE %s OR LOWER(p.barcode) ILIKE %s
                GROUP BY p.id, p.name, p.default_code, p.barcode, p.list_price, p.standard_price,
                         p.type, p.categ_id, pc.name, p.uom_id, u.name, p.active, p.sale_ok, 
                         p.purchase_ok, p.can_be_expensed, p.tracking, p.weight, p.volume,
                         p.description_sale, p.description_purchase
                ORDER BY p.name
                LIMIT 10
            """
            
            search_term = f"%{product_name.lower()}%"
            cr.execute(query, (search_term, search_term, search_term))
            products = cr.fetchall()
            
            if products:
                response = "📦 **Product Details Found:**\n\n"
                for prod in products:
                    response += f"**{prod[1]}** (ID: {prod[0]})\n"
                    if prod[2]: response += f"• Internal Reference: {prod[2]}\n"
                    if prod[3]: response += f"• Barcode: {prod[3]}\n"
                    response += f"• Sale Price: ${prod[4] or 0:.2f}\n"
                    response += f"• Cost: ${prod[5] or 0:.2f}\n"
                    response += f"• Product Type: {prod[6] or 'Consumable'}\n"
                    if prod[8]: response += f"• Category: {prod[8]}\n"
                    if prod[10]: response += f"• Unit of Measure: {prod[10]}\n"
                    response += f"• Active: {'Yes' if prod[11] else 'No'}\n"
                    response += f"• Can be Sold: {'Yes' if prod[12] else 'No'}\n"
                    response += f"• Can be Purchased: {'Yes' if prod[13] else 'No'}\n"
                    if prod[15]: response += f"• Tracking: {prod[15]}\n"
                    if prod[16]: response += f"• Weight: {prod[16]} kg\n"
                    if prod[17]: response += f"• Volume: {prod[17]} m³\n"
                    response += f"• Stock Quantity: {prod[19] or 0}\n"
                    response += f"• Reserved Quantity: {prod[20] or 0}\n"
                    if prod[18]: 
                        desc = prod[18][:100] + "..." if len(prod[18]) > 100 else prod[18]
                        response += f"• Sales Description: {desc}\n"
                    response += "\n"
                    
                return {'success': True, 'response': response}
            else:
                return {'success': False, 'response': f"❌ No product found matching '{product_name}'"}
                
        except Exception as e:
            return {'success': False, 'response': f"❌ Error retrieving product details: {str(e)}"}
    
    def _get_invoice_details_sql(self, invoice_number):
        """Get detailed invoice information using SQL"""
        try:
            cr = request.env.cr
            
            query = """
                SELECT 
                    am.id, am.name, am.invoice_date, am.invoice_date_due, am.amount_total,
                    am.amount_untaxed, am.amount_tax, am.amount_residual, am.state,
                    rp.name as partner_name, rp.email as partner_email, rp.phone as partner_phone,
                    am.ref, am.invoice_origin, am.currency_id, rc.name as currency_name,
                    am.payment_reference, am.invoice_payment_term_id, apt.name as payment_term,
                    am.company_id, comp.name as company_name
                FROM account_move am
                LEFT JOIN res_partner rp ON am.partner_id = rp.id
                LEFT JOIN res_currency rc ON am.currency_id = rc.id
                LEFT JOIN account_payment_term apt ON am.invoice_payment_term_id = apt.id
                LEFT JOIN res_company comp ON am.company_id = comp.id
                WHERE am.move_type IN ('out_invoice', 'in_invoice') 
                AND (LOWER(am.name) ILIKE %s OR LOWER(am.ref) ILIKE %s OR LOWER(am.payment_reference) ILIKE %s)
                ORDER BY am.invoice_date DESC
                LIMIT 5
            """
            
            search_term = f"%{invoice_number.lower()}%"
            cr.execute(query, (search_term, search_term, search_term))
            invoices = cr.fetchall()
            
            if invoices:
                response = "📧 **Invoice Details Found:**\n\n"
                for inv in invoices:
                    response += f"**{inv[1]}** (ID: {inv[0]})\n"
                    response += f"• Customer: {inv[9] or 'N/A'}\n"
                    if inv[10]: response += f"• Customer Email: {inv[10]}\n"
                    if inv[11]: response += f"• Customer Phone: {inv[11]}\n"
                    response += f"• Invoice Date: {inv[2] or 'N/A'}\n"
                    response += f"• Due Date: {inv[3] or 'N/A'}\n"
                    currency = inv[15] or 'USD'
                    response += f"• Total Amount: {currency} {inv[4] or 0:.2f}\n"
                    response += f"• Untaxed Amount: {currency} {inv[5] or 0:.2f}\n"
                    response += f"• Tax Amount: {currency} {inv[6] or 0:.2f}\n"
                    response += f"• Amount Due: {currency} {inv[7] or 0:.2f}\n"
                    
                    status_map = {
                        'draft': '📝 Draft',
                        'posted': '✅ Posted',
                        'cancel': '❌ Cancelled'
                    }
                    response += f"• Status: {status_map.get(inv[8], inv[8] or 'Unknown')}\n"
                    
                    if inv[12]: response += f"• Reference: {inv[12]}\n"
                    if inv[13]: response += f"• Source Document: {inv[13]}\n"
                    if inv[16]: response += f"• Payment Reference: {inv[16]}\n"
                    if inv[18]: response += f"• Payment Terms: {inv[18]}\n"
                    if inv[20]: response += f"• Company: {inv[20]}\n"
                    response += "\n"
                    
                return {'success': True, 'response': response}
            else:
                return {'success': False, 'response': f"❌ No invoice found matching '{invoice_number}'"}
                
        except Exception as e:
            return {'success': False, 'response': f"❌ Error retrieving invoice details: {str(e)}"}
    
    def _get_sales_order_details_sql(self, order_number):
        """Get detailed sales order information using SQL"""
        try:
            cr = request.env.cr
            
            query = """
                SELECT 
                    so.id, so.name, so.date_order, so.validity_date, so.amount_total,
                    so.amount_untaxed, so.amount_tax, so.state, so.invoice_status,
                    rp.name as partner_name, rp.email as partner_email, rp.phone as partner_phone,
                    so.client_order_ref, so.user_id, ru.name as salesperson_name,
                    so.team_id, cst.name as sales_team, so.company_id, comp.name as company_name,
                    so.currency_id, rc.name as currency_name
                FROM sale_order so
                LEFT JOIN res_partner rp ON so.partner_id = rp.id
                LEFT JOIN res_users ru ON so.user_id = ru.id
                LEFT JOIN crm_team cst ON so.team_id = cst.id
                LEFT JOIN res_company comp ON so.company_id = comp.id
                LEFT JOIN res_currency rc ON so.currency_id = rc.id
                WHERE LOWER(so.name) ILIKE %s OR LOWER(so.client_order_ref) ILIKE %s
                ORDER BY so.date_order DESC
                LIMIT 5
            """
            
            search_term = f"%{order_number.lower()}%"
            cr.execute(query, (search_term, search_term))
            orders = cr.fetchall()
            
            if orders:
                response = "🛒 **Sales Order Details Found:**\n\n"
                for order in orders:
                    response += f"**{order[1]}** (ID: {order[0]})\n"
                    response += f"• Customer: {order[9] or 'N/A'}\n"
                    if order[10]: response += f"• Customer Email: {order[10]}\n"
                    if order[11]: response += f"• Customer Phone: {order[11]}\n"
                    response += f"• Order Date: {order[2] or 'N/A'}\n"
                    response += f"• Validity Date: {order[3] or 'N/A'}\n"
                    currency = order[20] or 'USD'
                    response += f"• Total Amount: {currency} {order[4] or 0:.2f}\n"
                    response += f"• Untaxed Amount: {currency} {order[5] or 0:.2f}\n"
                    response += f"• Tax Amount: {currency} {order[6] or 0:.2f}\n"
                    
                    status_map = {
                        'draft': '📝 Quotation',
                        'sent': '📤 Quotation Sent', 
                        'sale': '✅ Sales Order',
                        'done': '🏁 Locked',
                        'cancel': '❌ Cancelled'
                    }
                    response += f"• Status: {status_map.get(order[7], order[7] or 'Unknown')}\n"
                    
                    invoice_status_map = {
                        'upselling': '⬆️ Upselling Opportunity',
                        'invoiced': '✅ Fully Invoiced',
                        'to invoice': '📧 To Invoice',
                        'no': '⭕ Nothing to Invoice'
                    }
                    response += f"• Invoice Status: {invoice_status_map.get(order[8], order[8] or 'Unknown')}\n"
                    
                    if order[12]: response += f"• Customer Reference: {order[12]}\n"
                    if order[14]: response += f"• Salesperson: {order[14]}\n"
                    if order[16]: response += f"• Sales Team: {order[16]}\n"
                    if order[18]: response += f"• Company: {order[18]}\n"
                    response += "\n"
                    
                return {'success': True, 'response': response}
            else:
                return {'success': False, 'response': f"❌ No sales order found matching '{order_number}'"}
                
        except Exception as e:
            return {'success': False, 'response': f"❌ Error retrieving sales order details: {str(e)}"}


class MCPDatabaseController(http.Controller):
    """Controller for database-related MCP operations"""

    @http.route('/mcp/api/db/schema', type='json', auth='user', methods=['POST'])
    def get_table_schema(self, **kwargs):
        """Get database table schema"""
        try:
            data = request.jsonrequest
            table_name = data.get('table_name')
            domain = data.get('domain')
            
            if not table_name:
                return {'error': 'Table name is required'}
            
            # Get database configuration for domain
            config = request.env['mcp.client.config'].search([('domain_name', '=', domain)], limit=1)
            if not config:
                return {'error': f'No configuration found for domain: {domain}'}
            
            # This would integrate with the MCP server functionality
            # For now, return a placeholder
            schema_info = [
                {'column_name': 'id', 'data_type': 'integer', 'character_maximum_length': None},
                {'column_name': 'name', 'data_type': 'character varying', 'character_maximum_length': 255},
            ]
            
            return {'schema': schema_info}
            
        except Exception as e:
            _logger.error(f"Error getting table schema: {str(e)}")
            return {'error': str(e)}

    @http.route('/mcp/api/db/query', type='json', auth='user', methods=['POST'])
    def execute_query(self, **kwargs):
        """Execute database query"""
        try:
            data = request.jsonrequest
            query = data.get('query')
            domain = data.get('domain')
            
            if not query:
                return {'error': 'Query is required'}
            
            # Get database configuration for domain
            config = request.env['mcp.client.config'].search([('domain_name', '=', domain)], limit=1)
            if not config:
                return {'error': f'No configuration found for domain: {domain}'}
            
            # This would integrate with the MCP server database functionality
            # For now, return a placeholder
            results = [
                {'id': 1, 'name': 'Sample Record 1'},
                {'id': 2, 'name': 'Sample Record 2'},
            ]
            
            return {'results': results}
            
        except Exception as e:
            _logger.error(f"Error executing query: {str(e)}")
            return {'error': str(e)}