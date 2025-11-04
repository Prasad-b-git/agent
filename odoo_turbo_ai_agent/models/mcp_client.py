import asyncio
import json
from contextlib import AsyncExitStack
from dataclasses import asdict
from typing import Optional, Dict, List

from odoo import models, fields, api
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from openai import AsyncOpenAI
    from openai.types.chat import (
        ChatCompletionAssistantMessageParam,
        ChatCompletionMessageParam,
        ChatCompletionMessageToolCallParam
    )
except ImportError:
    _logger.warning("OpenAI not available - using direct processing only")
    AsyncOpenAI = None

class MCPClient(models.Model):
    _name = 'mcp.client'
    _description = 'Model Context Protocol Client'

    name = fields.Char(string='Name', required=True)
    model_type = fields.Selection([
        ('openai', 'OpenAI'),
        ('anthropic', 'Anthropic'),
        ('local', 'Local Model')
    ], string='Model Type', default='openai')
    api_key = fields.Char(string='API Key')
    is_active = fields.Boolean(string='Active', default=True)

    def __init__(self, registry, cr):
        super().__init__(registry, cr)
        self.llm_client = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize the OpenAI client if API key is available"""
        try:
            # Get API key from system parameters or config
            api_key = self.env['ir.config_parameter'].sudo().get_param('openai.api_key')
            if api_key and AsyncOpenAI:
                self.llm_client = AsyncOpenAI(api_key=api_key)
                _logger.info("OpenAI client initialized successfully")
            else:
                _logger.info("No OpenAI API key found - using direct processing only")
        except Exception as e:
            _logger.error(f"Failed to initialize OpenAI client: {e}")

    async def process_message(self, message: str, model: str = "gpt-4-turbo"):
        """Process a message using AI-driven query generation"""
        # If no OpenAI client, use direct pattern matching for common queries
        if not self.llm_client:
            return self._process_message_direct(message)
        
        try:
            # Send user prompt to AI to get query instructions
            query_instructions = await self._get_query_instructions_from_ai(message)
            
            # Execute the query based on AI instructions
            if query_instructions:
                return self._execute_query_instructions(query_instructions)
            else:
                # Fallback to direct processing if AI fails
                return self._process_message_direct(message)
            
        except Exception as e:
            _logger.error(f"Error processing message: {e}")
            # Fallback to direct processing on error
            return self._process_message_direct(message)
    
    def _process_message_direct(self, message: str):
        """Enhanced direct message processing with comprehensive addon coverage"""
        message_lower = message.lower().strip()
        
        # 🏢 ADDON INFORMATION QUERIES
        if any(phrase in message_lower for phrase in ['addon', 'module', 'app']):
            return self._handle_addon_queries(message)
        
        # 📊 ANALYTICS AND REPORTING QUERIES
        if any(phrase in message_lower for phrase in ['analytics', 'report', 'summary', 'breakdown', 'statistics']):
            return self._handle_analytics_queries(message)
        
        # 🔍 SEARCH AND FILTER QUERIES
        if any(phrase in message_lower for phrase in ['search', 'find', 'filter', 'where']):
            return self._handle_search_queries(message)
        
        # 💰 ACCOUNTING & FINANCE
        if any(phrase in message_lower for phrase in ['invoice', 'bill', 'payment', 'account', 'finance']):
            return self._handle_accounting_queries(message)
        
        # 🛒 SALES & CRM
        if any(phrase in message_lower for phrase in ['sale', 'order', 'quotation', 'customer', 'crm', 'lead', 'opportunity']):
            return self._handle_sales_queries(message)
        
        # 📦 INVENTORY & PRODUCTS
        if any(phrase in message_lower for phrase in ['product', 'stock', 'inventory', 'warehouse']):
            return self._handle_inventory_queries(message)
        
        # 👥 HR & EMPLOYEES
        if any(phrase in message_lower for phrase in ['employee', 'hr', 'staff', 'department', 'payroll']):
            return self._handle_hr_queries(message)
        
        # 🚚 PURCHASE & PROCUREMENT
        if any(phrase in message_lower for phrase in ['purchase', 'supplier', 'vendor', 'procurement', 'rfq']):
            return self._handle_purchase_queries(message)
        
        # 📋 PROJECT MANAGEMENT
        if any(phrase in message_lower for phrase in ['project', 'task', 'timesheet', 'planning']):
            return self._handle_project_queries(message)
        
        # 🌐 WEBSITE & ECOMMERCE
        if any(phrase in message_lower for phrase in ['website', 'ecommerce', 'web', 'online']):
            return self._handle_website_queries(message)
        
        # ⚙️ SYSTEM & CONFIGURATION
        if any(phrase in message_lower for phrase in ['config', 'setting', 'system', 'database', 'user']):
            return self._handle_system_queries(message)
        
        # 📱 MANUFACTURING & MRP
        if any(phrase in message_lower for phrase in ['manufacturing', 'mrp', 'production', 'bom']):
            return self._handle_manufacturing_queries(message)
        
        # Default enhanced suggestions with addon context
        return self._get_enhanced_suggestions()

    def _handle_addon_queries(self, message):
        """Handle queries about Odoo addons and modules"""
        message_lower = message.lower()
        
        # Core addon information database
        addon_info = {
            'base': {
                'name': 'Base',
                'category': 'Core System',
                'description': 'Foundation module with contacts, users, companies',
                'key_models': ['res.partner', 'res.users', 'res.company'],
                'importance': 10,
                'use_cases': ['User management', 'Partner/contact management', 'System configuration']
            },
            'account': {
                'name': 'Accounting',
                'category': 'Finance',
                'description': 'Complete accounting with invoices, payments, reports',
                'key_models': ['account.move', 'account.payment', 'account.journal'],
                'importance': 9,
                'use_cases': ['Invoice management', 'Payment processing', 'Financial reporting']
            },
            'crm': {
                'name': 'CRM',
                'category': 'Sales',
                'description': 'Customer Relationship Management',
                'key_models': ['crm.lead', 'crm.stage', 'crm.team'],
                'importance': 9,
                'use_cases': ['Lead management', 'Opportunity tracking', 'Sales pipeline']
            },
            'sale': {
                'name': 'Sales',
                'category': 'Sales',
                'description': 'Sales orders and quotations',
                'key_models': ['sale.order', 'sale.order.line'],
                'importance': 9,
                'use_cases': ['Quotation creation', 'Order processing', 'Customer invoicing']
            },
            'stock': {
                'name': 'Inventory',
                'category': 'Inventory',
                'description': 'Warehouse and inventory management',
                'key_models': ['stock.move', 'stock.picking', 'stock.quant'],
                'importance': 8,
                'use_cases': ['Inventory tracking', 'Warehouse operations', 'Stock movements']
            },
            'hr': {
                'name': 'Human Resources',
                'category': 'HR',
                'description': 'Employee management and HR processes',
                'key_models': ['hr.employee', 'hr.department', 'hr.contract'],
                'importance': 8,
                'use_cases': ['Employee records', 'Department management', 'Payroll processing']
            },
            'project': {
                'name': 'Project Management',
                'category': 'Project',
                'description': 'Project and task management',
                'key_models': ['project.project', 'project.task'],
                'importance': 7,
                'use_cases': ['Project planning', 'Task management', 'Time tracking']
            }
        }
        
        # Search for specific addon
        for addon_key, info in addon_info.items():
            if addon_key in message_lower or info['name'].lower() in message_lower:
                return json.dumps({
                    'success': True,
                    'type': 'addon_info',
                    'addon': addon_key,
                    'details': info,
                    'query_examples': [
                        f"Show {info['key_models'][0]} records",
                        f"List active {info['category'].lower()} data",
                        f"Find {addon_key} configuration"
                    ],
                    'message': f"Information about {info['name']} addon"
                }, indent=2)
        
        # General addon listing
        if 'list' in message_lower or 'all' in message_lower:
            sorted_addons = sorted(addon_info.items(), key=lambda x: x[1]['importance'], reverse=True)
            return json.dumps({
                'success': True,
                'type': 'addon_list',
                'addons': [{'key': k, **v} for k, v in sorted_addons],
                'count': len(sorted_addons),
                'message': 'Available Odoo addons ordered by importance'
            }, indent=2)
        
        return json.dumps({
            'success': False,
            'message': 'Addon not found. Available addons: base, account, crm, sale, stock, hr, project'
        }, indent=2)

    def _handle_analytics_queries(self, message):
        """Handle analytics and reporting queries"""
        message_lower = message.lower()
        
        if 'sales' in message_lower and any(word in message_lower for word in ['trend', 'report', 'analytics']):
            try:
                # Sales analytics
                orders = self.env['sale.order'].search([
                    ('state', 'in', ['sale', 'done']),
                    ('date_order', '>=', fields.Date.today().replace(day=1))  # This month
                ])
                
                total_amount = sum(orders.mapped('amount_total'))
                avg_order_value = total_amount / len(orders) if orders else 0
                
                analytics_data = {
                    'period': 'Current Month',
                    'total_orders': len(orders),
                    'total_revenue': f"{total_amount:.2f}",
                    'average_order_value': f"{avg_order_value:.2f}",
                    'top_customers': self._get_top_customers(orders)
                }
                
                return json.dumps({
                    'success': True,
                    'type': 'sales_analytics',
                    'analytics': analytics_data,
                    'message': 'Sales analytics for current month'
                }, indent=2)
            except Exception as e:
                return json.dumps({'error': f"Sales analytics error: {str(e)}"}, indent=2)
        
        elif 'inventory' in message_lower or 'stock' in message_lower:
            try:
                # Inventory analytics
                products = self.env['product.product'].search([('type', '=', 'product')])
                low_stock = products.filtered(lambda p: p.qty_available <= 5)
                out_of_stock = products.filtered(lambda p: p.qty_available <= 0)
                
                inventory_data = {
                    'total_products': len(products),
                    'low_stock_count': len(low_stock),
                    'out_of_stock_count': len(out_of_stock),
                    'low_stock_items': [{'name': p.name, 'qty': p.qty_available} for p in low_stock[:10]]
                }
                
                return json.dumps({
                    'success': True,
                    'type': 'inventory_analytics',
                    'analytics': inventory_data,
                    'message': 'Inventory analytics summary'
                }, indent=2)
            except Exception as e:
                return json.dumps({'error': f"Inventory analytics error: {str(e)}"}, indent=2)
        
        return json.dumps({
            'success': False,
            'message': 'Available analytics: sales analytics, inventory analytics, customer analytics'
        }, indent=2)

    def _handle_search_queries(self, message):
        """Enhanced search functionality across models"""
        message_lower = message.lower()
        
        # Extract search terms
        import re
        search_patterns = [
            r'search (?:for )?(.+)',
            r'find (.+)',
            r'look for (.+)',
            r'show me (.+)'
        ]
        
        search_term = None
        for pattern in search_patterns:
            match = re.search(pattern, message_lower)
            if match:
                search_term = match.group(1).strip()
                break
        
        if not search_term:
            return json.dumps({
                'success': False,
                'message': 'Please specify what to search for (e.g., "search for customer ABC")'
            }, indent=2)
        
        # Multi-model search
        results = {}
        
        # Search partners
        try:
            partners = self.env['res.partner'].search([
                ('name', 'ilike', search_term)
            ], limit=5)
            if partners:
                results['partners'] = [{'id': p.id, 'name': p.name, 'type': 'Company' if p.is_company else 'Contact'} for p in partners]
        except:
            pass
        
        # Search products
        try:
            products = self.env['product.product'].search([
                '|', ('name', 'ilike', search_term), ('default_code', 'ilike', search_term)
            ], limit=5)
            if products:
                results['products'] = [{'id': p.id, 'name': p.name, 'code': p.default_code} for p in products]
        except:
            pass
        
        return json.dumps({
            'success': True,
            'type': 'multi_search',
            'search_term': search_term,
            'results': results,
            'message': f"Search results for '{search_term}'"
        }, indent=2)

    def _handle_accounting_queries(self, message):
        """Handle accounting and finance related queries with direct database access"""
        message_lower = message.lower()
        
        if 'unpaid' in message_lower and 'invoice' in message_lower:
            try:
                # Use direct database query like MCP server
                query = """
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
                        am.ref,
                        CASE 
                            WHEN am.invoice_date IS NOT NULL 
                            THEN CURRENT_DATE - am.invoice_date 
                            ELSE 0 
                        END as days_overdue
                    FROM account_move am
                    LEFT JOIN res_partner rp ON am.partner_id = rp.id
                    WHERE am.move_type = 'out_invoice' 
                    AND am.payment_state = 'not_paid'
                    AND am.state = 'posted'
                    ORDER BY am.invoice_date DESC
                    LIMIT 50
                """
                
                self.env.cr.execute(query)
                raw_results = self.env.cr.fetchall()
                
                result_data = []
                total_unpaid = 0
                overdue_count = 0
                critical_overdue = 0
                
                for row in raw_results:
                    (invoice_id, name, invoice_date, partner_name, amount_total, 
                     amount_residual, state, payment_state, move_type, ref, days_overdue) = row
                    
                    residual = float(amount_residual or 0)
                    total_unpaid += residual
                    
                    days = int(days_overdue or 0)
                    if days > 0:
                        overdue_count += 1
                    if days > 30:
                        critical_overdue += 1
                    
                    # Determine urgency based on days overdue
                    if days > 60:
                        urgency = 'CRITICAL'
                        status = 'Critically Overdue'
                    elif days > 30:
                        urgency = 'HIGH'
                        status = 'Overdue'
                    elif days > 0:
                        urgency = 'MEDIUM'
                        status = 'Past Due'
                    else:
                        urgency = 'LOW'
                        status = 'Current'
                    
                    result_data.append({
                        'id': invoice_id,
                        'name': name,
                        'partner_name': partner_name,
                        'amount_total': f"{float(amount_total or 0):.2f}",
                        'amount_residual': f"{residual:.2f}",
                        'invoice_date': str(invoice_date) if invoice_date else 'N/A',
                        'days_overdue': days,
                        'urgency': urgency,
                        'status': status,
                        'payment_state': payment_state,
                        'reference': ref or 'N/A'
                    })
                
                response = {
                    'success': True,
                    'model': 'account.move',
                    'query_type': 'unpaid_invoices',
                    'query': 'Unpaid customer invoices',
                    'timestamp': fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'results': {
                        'count': len(result_data),
                        'total_unpaid': f"{total_unpaid:.2f}",
                        'records': result_data
                    },
                    'analytics': {
                        'total_invoices': len(result_data),
                        'total_amount': f"{total_unpaid:.2f}",
                        'overdue_count': overdue_count,
                        'critical_overdue': critical_overdue,
                        'current_invoices': len(result_data) - overdue_count,
                        'avg_invoice_amount': f"{(total_unpaid / len(result_data)):.2f}" if result_data else "0.00"
                    },
                    'alerts': [
                        f"💰 ${total_unpaid:.2f} in unpaid invoices",
                        f"⚠️ {overdue_count} invoices are overdue",
                        f"🚨 {critical_overdue} invoices are critically overdue (>30 days)"
                    ],
                    'actions': [
                        "Send payment reminders for overdue invoices",
                        "Follow up on critical accounts",
                        "Review credit limits for chronic late payers",
                        "Consider collection actions for 60+ day overdue"
                    ],
                    'message': f"Found {len(result_data)} unpaid invoices totaling ${total_unpaid:.2f} ({overdue_count} overdue)"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching unpaid invoices: {str(e)}"}, indent=2)
        
        # All invoices
        elif any(phrase in message_lower for phrase in ['all invoices', 'invoices', 'customer invoices']):
            try:
                query = """
                    SELECT
                        am.id,
                        am.name,
                        am.invoice_date,
                        rp.name as partner_name,
                        am.amount_total,
                        am.state,
                        am.payment_state,
                        am.move_type
                    FROM account_move am
                    LEFT JOIN res_partner rp ON am.partner_id = rp.id
                    WHERE am.move_type = 'out_invoice'
                    ORDER BY am.invoice_date DESC
                    LIMIT 100
                """
                
                self.env.cr.execute(query)
                raw_results = self.env.cr.fetchall()
                
                result_data = []
                total_amount = 0
                
                for row in raw_results:
                    (invoice_id, name, invoice_date, partner_name, amount_total, state, payment_state, move_type) = row
                    
                    amount = float(amount_total or 0)
                    total_amount += amount
                    
                    result_data.append({
                        'id': invoice_id,
                        'name': name,
                        'partner_name': partner_name,
                        'amount_total': f"{amount:.2f}",
                        'invoice_date': str(invoice_date) if invoice_date else 'N/A',
                        'state': state,
                        'payment_state': payment_state,
                        'move_type': move_type
                    })
                
                response = {
                    'success': True,
                    'model': 'account.move',
                    'query_type': 'all_invoices',
                    'query': 'All customer invoices',
                    'results': {
                        'count': len(result_data),
                        'total_amount': f"{total_amount:.2f}",
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} customer invoices totaling ${total_amount:.2f}"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching invoices: {str(e)}"}, indent=2)
        
        return self._process_original_message(message)

    def _process_original_message(self, message):
        """Process with original enhanced logic"""
        message_lower = message.lower().strip()
        
        # Products with low stock (original logic enhanced)
        if any(phrase in message_lower for phrase in ['low stock', 'products with low', 'stock below']):
            try:
                products = self.env['product.product'].search([
                    ('type', '=', 'product'),  # Only storable products
                    ('qty_available', '<=', 10)  # Low stock threshold
                ], limit=50)
                
                result_data = []
                for product in products:
                    result_data.append({
                        'id': product.id,
                        'name': product.name,
                        'default_code': product.default_code or 'N/A',
                        'qty_available': product.qty_available,
                        'virtual_available': product.virtual_available,
                        'list_price': f"{product.list_price:.2f}",
                        'category': product.categ_id.name if product.categ_id else 'N/A',
                        'supplier': product.seller_ids[0].partner_id.name if product.seller_ids else 'N/A'
                    })
                
                response = {
                    'success': True,
                    'model': 'product.product',
                    'query': 'Products with low stock (≤ 10 units)',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'analytics': {
                        'critical_stock': len([p for p in result_data if p['qty_available'] <= 0]),
                        'low_stock': len([p for p in result_data if 0 < p['qty_available'] <= 5]),
                        'reorder_recommended': len([p for p in result_data if 5 < p['qty_available'] <= 10])
                    },
                    'message': f"Found {len(result_data)} products with low stock"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching low stock products: {str(e)}"}, indent=2)
        
        # Confirmed purchase orders
        elif any(phrase in message_lower for phrase in ['confirmed purchase', 'purchase order', 'approved purchase']):
            try:
                orders = self.env['purchase.order'].search([
                    ('state', 'in', ['purchase', 'done'])  # Confirmed states
                ], limit=50, order='date_order desc')
                
                result_data = []
                for order in orders:
                    result_data.append({
                        'id': order.id,
                        'name': order.name,
                        'partner_id': {
                            'id': order.partner_id.id,
                            'name': order.partner_id.name
                        },
                        'amount_total': f"{order.amount_total:.2f}",
                        'date_order': str(order.date_order),
                        'state': order.state,
                        'receipt_reminder_email': getattr(order, 'receipt_reminder_email', False)
                    })
                
                response = {
                    'success': True,
                    'model': 'purchase.order',
                    'query': 'Confirmed purchase orders',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} confirmed purchase orders"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching purchase orders: {str(e)}"}, indent=2)
        
        # Draft sales orders
        elif any(phrase in message_lower for phrase in ['draft sales', 'quotation', 'draft order']):
            try:
                orders = self.env['sale.order'].search([
                    ('state', '=', 'draft')
                ], limit=50, order='date_order desc')
                
                result_data = []
                for order in orders:
                    result_data.append({
                        'id': order.id,
                        'name': order.name,
                        'partner_id': {
                            'id': order.partner_id.id,
                            'name': order.partner_id.name
                        },
                        'amount_total': f"{order.amount_total:.2f}",
                        'date_order': str(order.date_order),
                        'state': order.state,
                        'validity_date': str(order.validity_date) if order.validity_date else None
                    })
                
                response = {
                    'success': True,
                    'model': 'sale.order', 
                    'query': 'Draft sales orders',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} draft sales orders"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching sales orders: {str(e)}"}, indent=2)
        
        # Product search by name
        elif any(phrase in message_lower for phrase in ['product', 'find', 'details']):
            # Extract product name from the message
            import re
            patterns = [
                r'product (.+)',
                r'find (.+)',
                r'details.*?(?:of|for) (.+)',
                r'show me (.+)'
            ]
            
            product_name = None
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    product_name = match.group(1).strip()
                    break
            
            if product_name:
                try:
                    products = self.env['product.product'].search([
                        ('name', 'ilike', product_name)
                    ], limit=10)
                    
                    if products:
                        result_data = []
                        for product in products:
                            result_data.append({
                                'id': product.id,
                                'name': product.name,
                                'default_code': product.default_code or 'N/A',
                                'list_price': f"{product.list_price:.2f}",
                                'standard_price': f"{product.standard_price:.2f}",
                                'qty_available': product.qty_available,
                                'virtual_available': product.virtual_available,
                                'category': product.categ_id.name if product.categ_id else 'N/A',
                                'type': product.type,
                                'active': product.active
                            })
                        
                        response = {
                            'success': True,
                            'model': 'product.product',
                            'query': f'Search for product: {product_name}',
                            'results': {
                                'count': len(result_data),
                                'records': result_data
                            },
                            'message': f"Found {len(result_data)} products matching '{product_name}'"
                        }
                        return json.dumps(response, indent=2)
                    else:
                        return json.dumps({
                            'success': False,
                            'message': f"No products found matching '{product_name}'"
                        }, indent=2)
                        
                except Exception as e:
                    return json.dumps({'error': f"Error searching products: {str(e)}"}, indent=2)
        
        # Continue with original processing for other patterns
        return self._process_original_patterns(message)

    def _handle_sales_queries(self, message):
        """Handle sales and CRM queries with direct database access"""
        message_lower = message.lower()
        
        if 'draft' in message_lower and any(word in message_lower for word in ['sales', 'order', 'quotation']):
            try:
                # Use direct database query like MCP server for comprehensive data
                query = """
                    SELECT
                        so.id AS order_id,
                        so.name AS order_name,
                        rp.name AS customer_name,
                        so.amount_total,
                        so.amount_untaxed,
                        so.date_order,
                        so.validity_date,
                        so.state AS order_status,
                        ru.name AS salesperson,
                        so.invoice_status,
                        so.client_order_ref
                    FROM sale_order so
                    LEFT JOIN res_partner rp ON so.partner_id = rp.id
                    LEFT JOIN res_users ru ON so.user_id = ru.id
                    WHERE so.state = 'draft'
                    ORDER BY so.date_order DESC
                    LIMIT 50
                """
                
                self.env.cr.execute(query)
                raw_results = self.env.cr.fetchall()
                
                result_data = []
                total_value = 0
                expired_count = 0
                
                for row in raw_results:
                    (order_id, order_name, customer_name, amount_total, amount_untaxed,
                     date_order, validity_date, order_status, salesperson, invoice_status, client_ref) = row
                    
                    amount = float(amount_total or 0)
                    total_value += amount
                    
                    # Check if quotation is expired
                    is_expired = False
                    if validity_date:
                        from datetime import datetime, date
                        if isinstance(validity_date, str):
                            validity_date = datetime.strptime(validity_date, '%Y-%m-%d').date()
                        if validity_date < date.today():
                            is_expired = True
                            expired_count += 1
                    
                    result_data.append({
                        'order_id': order_id,
                        'order_name': order_name,
                        'customer_name': customer_name,
                        'amount_total': f"{amount:.2f}",
                        'amount_untaxed': f"{float(amount_untaxed or 0):.2f}",
                        'date_order': str(date_order) if date_order else 'N/A',
                        'validity_date': str(validity_date) if validity_date else 'No expiry',
                        'is_expired': is_expired,
                        'salesperson': salesperson or 'Unassigned',
                        'invoice_status': invoice_status or 'N/A',
                        'client_reference': client_ref or 'N/A',
                        'status_display': 'Quotation (Draft)'
                    })
                
                response = {
                    'success': True,
                    'model': 'sale.order',
                    'query_type': 'draft_quotations',
                    'query': 'Draft sales orders (quotations)',
                    'timestamp': fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'results': {
                        'count': len(result_data),
                        'total_value': f"{total_value:.2f}",
                        'records': result_data
                    },
                    'analytics': {
                        'total_quotations': len(result_data),
                        'total_value': f"{total_value:.2f}",
                        'expired_quotations': expired_count,
                        'active_quotations': len(result_data) - expired_count,
                        'average_value': f"{(total_value / len(result_data)):.2f}" if result_data else "0.00"
                    },
                    'alerts': [
                        f"📋 {len(result_data)} draft quotations worth ${total_value:.2f}",
                        f"⏰ {expired_count} quotations have expired",
                        f"✅ {len(result_data) - expired_count} quotations are still active"
                    ],
                    'message': f"Found {len(result_data)} draft quotations worth ${total_value:.2f} ({expired_count} expired)"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching sales orders: {str(e)}"}, indent=2)
        
        # All sales orders
        elif any(phrase in message_lower for phrase in ['sales orders', 'confirmed orders', 'all sales']):
            try:
                query = """
                    SELECT
                        so.id AS order_id,
                        so.name AS order_name,
                        rp.name AS customer_name,
                        so.amount_total,
                        so.date_order,
                        so.state AS order_status,
                        ru.name AS salesperson,
                        so.invoice_status
                    FROM sale_order so
                    LEFT JOIN res_partner rp ON so.partner_id = rp.id
                    LEFT JOIN res_users ru ON so.user_id = ru.id
                    WHERE so.state IN ('sale', 'done')
                    ORDER BY so.date_order DESC
                    LIMIT 100
                """
                
                self.env.cr.execute(query)
                raw_results = self.env.cr.fetchall()
                
                result_data = []
                total_value = 0
                
                for row in raw_results:
                    (order_id, order_name, customer_name, amount_total, date_order, order_status, salesperson, invoice_status) = row
                    
                    amount = float(amount_total or 0)
                    total_value += amount
                    
                    result_data.append({
                        'order_id': order_id,
                        'order_name': order_name,
                        'customer_name': customer_name,
                        'amount_total': f"{amount:.2f}",
                        'date_order': str(date_order) if date_order else 'N/A',
                        'order_status': order_status,
                        'salesperson': salesperson or 'Unassigned',
                        'invoice_status': invoice_status or 'N/A'
                    })
                
                response = {
                    'success': True,
                    'model': 'sale.order',
                    'query_type': 'confirmed_sales',
                    'query': 'Confirmed sales orders',
                    'results': {
                        'count': len(result_data),
                        'total_value': f"{total_value:.2f}",
                        'records': result_data
                    },
                    'analytics': {
                        'total_orders': len(result_data),
                        'total_revenue': f"{total_value:.2f}",
                        'average_order_value': f"{(total_value / len(result_data)):.2f}" if result_data else "0.00"
                    },
                    'message': f"Found {len(result_data)} confirmed sales orders worth ${total_value:.2f}"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching confirmed sales orders: {str(e)}"}, indent=2)
        
        return self._process_original_patterns(message)

    def _handle_inventory_queries(self, message):
        """Handle inventory and product queries with comprehensive database retrieval"""
        message_lower = message.lower()
        
        # Products with low stock - PRIORITIZE THIS CHECK FIRST
        if any(phrase in message_lower for phrase in ['low stock', 'products with low', 'stock below', 'low inventory', 'show products with low']):
            try:
                # Use direct database query similar to MCP server pattern for reliability
                query = """
                    SELECT 
                        pp.id,
                        pt.name,
                        pp.default_code,
                        COALESCE(SUM(sq.quantity), 0) as qty_available,
                        pt.list_price,
                        pt.standard_price,
                        pc.name as category,
                        pp.barcode,
                        pt.type,
                        pt.sale_ok,
                        pt.purchase_ok
                    FROM product_product pp
                    JOIN product_template pt ON pp.product_tmpl_id = pt.id
                    LEFT JOIN product_category pc ON pt.categ_id = pc.id
                    LEFT JOIN stock_quant sq ON pp.id = sq.product_id AND sq.location_id IN (
                        SELECT id FROM stock_location WHERE usage = 'internal'
                    )
                    WHERE pt.type = 'product' AND pp.active = TRUE
                    GROUP BY pp.id, pt.name, pp.default_code, pt.list_price, pt.standard_price, 
                             pc.name, pp.barcode, pt.type, pt.sale_ok, pt.purchase_ok
                    HAVING COALESCE(SUM(sq.quantity), 0) <= 10
                    ORDER BY COALESCE(SUM(sq.quantity), 0) ASC
                    LIMIT 50
                """
                
                self.env.cr.execute(query)
                raw_results = self.env.cr.fetchall()
                
                if not raw_results:
                    # Fallback to ORM if direct query fails
                    products = self.env['product.product'].search([
                        ('type', '=', 'product'),
                        ('qty_available', '<=', 10)
                    ], limit=50, order='qty_available asc')
                    
                    result_data = []
                    for product in products:
                        result_data.append({
                            'id': product.id,
                            'name': product.name,
                            'default_code': product.default_code or 'N/A',
                            'qty_available': product.qty_available,
                            'list_price': f"{product.list_price:.2f}",
                            'category': product.categ_id.name if product.categ_id else 'N/A'
                        })
                else:
                    # Process raw database results
                    result_data = []
                    for row in raw_results:
                        product_id, name, default_code, qty, list_price, std_price, category, barcode, ptype, sale_ok, purchase_ok = row
                        result_data.append({
                            'id': product_id,
                            'name': name,
                            'default_code': default_code or 'N/A',
                            'qty_available': float(qty or 0),
                            'list_price': f"{float(list_price or 0):.2f}",
                            'standard_price': f"{float(std_price or 0):.2f}",
                            'category': category or 'N/A',
                            'barcode': barcode or 'N/A',
                            'type': ptype,
                            'sale_ok': sale_ok,
                            'purchase_ok': purchase_ok
                        })
                
                # Add supplier information using ORM for additional data
                for item in result_data[:10]:  # Limit to prevent performance issues
                    try:
                        product = self.env['product.product'].browse(item['id'])
                        supplier_info = product.seller_ids[0] if product.seller_ids else None
                        if supplier_info:
                            item['supplier'] = supplier_info.partner_id.name
                            item['supplier_price'] = f"{supplier_info.price:.2f}" if supplier_info.price else 'N/A'
                            item['lead_time'] = f"{supplier_info.delay} days" if supplier_info.delay else 'N/A'
                        else:
                            item['supplier'] = 'No supplier'
                            item['supplier_price'] = 'N/A'
                            item['lead_time'] = 'N/A'
                    except:
                        item['supplier'] = 'Error fetching'
                        item['supplier_price'] = 'N/A'
                        item['lead_time'] = 'N/A'
                
                # Calculate analytics
                critical_stock = len([p for p in result_data if p['qty_available'] <= 0])
                low_stock = len([p for p in result_data if 0 < p['qty_available'] <= 5])
                reorder_recommended = len([p for p in result_data if 5 < p['qty_available'] <= 10])
                
                # Add status to each product
                for item in result_data:
                    qty = item['qty_available']
                    if qty <= 0:
                        item['status'] = 'Critical (Out of Stock)'
                        item['urgency'] = 'URGENT'
                    elif qty <= 5:
                        item['status'] = 'Low Stock'
                        item['urgency'] = 'HIGH'
                    else:
                        item['status'] = 'Reorder Soon'
                        item['urgency'] = 'MEDIUM'
                
                response = {
                    'success': True,
                    'model': 'product.product',
                    'query_type': 'low_stock_products',
                    'query': 'Products with low stock (≤ 10 units)',
                    'timestamp': fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'analytics': {
                        'critical_stock': critical_stock,
                        'low_stock': low_stock,
                        'reorder_recommended': reorder_recommended,
                        'total_products_analyzed': len(result_data),
                        'total_value_at_risk': sum([float(p['list_price'].replace(',', '')) * p['qty_available'] for p in result_data])
                    },
                    'recommendations': [
                        f"🔴 URGENT: {critical_stock} products are completely out of stock",
                        f"🟡 HIGH: {low_stock} products have critically low stock (1-5 units)",
                        f"🟠 MEDIUM: {reorder_recommended} products should be reordered soon (6-10 units)"
                    ],
                    'actions': [
                        "Create purchase orders for critical items",
                        "Review minimum stock levels",
                        "Contact suppliers for lead times",
                        "Update reorder rules"
                    ],
                    'message': f"📊 INVENTORY ALERT: Found {len(result_data)} products with low stock - {critical_stock} critical, {low_stock} low, {reorder_recommended} reorder soon"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({
                    'error': f"Error fetching low stock products: {str(e)}",
                    'fallback': 'Try: "list products" or "inventory status"',
                    'debug_info': str(e)
                }, indent=2)
        
        # All products listing
        elif any(phrase in message_lower for phrase in ['all products', 'list products', 'show products']):
            try:
                # Use direct database query like MCP server for comprehensive data
                query = """
                    SELECT 
                        pp.id AS product_id,
                        pt.name AS product_name,
                        pp.default_code AS internal_reference,
                        pp.barcode,
                        pt.list_price,
                        pt.standard_price,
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
                    LEFT JOIN stock_quant sq ON pp.id = sq.product_id AND sq.location_id IN (
                        SELECT id FROM stock_location WHERE usage = 'internal'
                    )
                    WHERE pp.active = TRUE
                    GROUP BY
                        pp.id, pt.name, pp.default_code, pp.barcode, pt.list_price, pt.standard_price,
                        pc.name, pt.type, pp.active, pt.sale_ok,
                        pt.purchase_ok, pt.detailed_type, pt.weight, pt.volume,
                        pt.description, pt.description_sale
                    ORDER BY pt.name
                    LIMIT 100
                """
                
                self.env.cr.execute(query)
                raw_results = self.env.cr.fetchall()
                
                result_data = []
                for row in raw_results:
                    (product_id, product_name, internal_reference, barcode, list_price, 
                     standard_price, category, ptype, active, can_be_sold, can_be_purchased,
                     detailed_type, weight, volume, description, description_sale, qty_available) = row
                    
                    result_data.append({
                        'product_id': product_id,
                        'product_name': product_name,
                        'internal_reference': internal_reference or 'N/A',
                        'barcode': barcode or 'N/A',
                        'list_price': f"{float(list_price or 0):.2f}",
                        'standard_price': f"{float(standard_price or 0):.2f}",
                        'category': category or 'Uncategorized',
                        'type': ptype,
                        'active': active,
                        'can_be_sold': can_be_sold,
                        'can_be_purchased': can_be_purchased,
                        'detailed_type': detailed_type,
                        'weight': float(weight or 0),
                        'volume': float(volume or 0),
                        'description': description or 'N/A',
                        'description_sale': description_sale or 'N/A',
                        'quantity_available': float(qty_available or 0)
                    })
                
                response = {
                    'success': True,
                    'model': 'product.product',
                    'query_type': 'all_products',
                    'query': 'All active products',
                    'timestamp': fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'analytics': {
                        'total_products': len(result_data),
                        'saleable_products': len([p for p in result_data if p['can_be_sold']]),
                        'purchaseable_products': len([p for p in result_data if p['can_be_purchased']]),
                        'total_inventory_value': sum([float(p['list_price'].replace(',', '')) * p['quantity_available'] for p in result_data])
                    },
                    'message': f"Retrieved {len(result_data)} active products from database"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching products: {str(e)}"}, indent=2)
        
        # Product search by name with enhanced results
        elif any(phrase in message_lower for phrase in ['product', 'find', 'details']):
            import re
            patterns = [
                r'product (.+)',
                r'find (.+)',
                r'details.*?(?:of|for) (.+)',
                r'show me (.+)'
            ]
            
            product_name = None
            for pattern in patterns:
                match = re.search(pattern, message_lower)
                if match:
                    product_name = match.group(1).strip()
                    break
            
            if product_name:
                try:
                    # Use database query for consistent results
                    query = """
                        SELECT 
                            pp.id,
                            pt.name,
                            pp.default_code,
                            pp.barcode,
                            pt.list_price,
                            pt.standard_price,
                            pc.name as category,
                            pt.type,
                            pp.active,
                            pt.sale_ok,
                            pt.purchase_ok,
                            pt.weight,
                            pt.volume,
                            COALESCE(SUM(sq.quantity), 0) as qty_available
                        FROM product_product pp
                        JOIN product_template pt ON pp.product_tmpl_id = pt.id
                        LEFT JOIN product_category pc ON pt.categ_id = pc.id
                        LEFT JOIN stock_quant sq ON pp.id = sq.product_id AND sq.location_id IN (
                            SELECT id FROM stock_location WHERE usage = 'internal'
                        )
                        WHERE pp.active = TRUE 
                        AND (pt.name ILIKE %s OR pp.default_code ILIKE %s)
                        GROUP BY pp.id, pt.name, pp.default_code, pp.barcode, pt.list_price, 
                                 pt.standard_price, pc.name, pt.type, pp.active, pt.sale_ok, 
                                 pt.purchase_ok, pt.weight, pt.volume
                        ORDER BY pt.name
                        LIMIT 10
                    """
                    
                    search_pattern = f"%{product_name}%"
                    self.env.cr.execute(query, (search_pattern, search_pattern))
                    raw_results = self.env.cr.fetchall()
                    
                    if raw_results:
                        result_data = []
                        for row in raw_results:
                            (product_id, name, default_code, barcode, list_price, standard_price,
                             category, ptype, active, sale_ok, purchase_ok, weight, volume, qty_available) = row
                            
                            result_data.append({
                                'id': product_id,
                                'name': name,
                                'default_code': default_code or 'N/A',
                                'barcode': barcode or 'N/A',
                                'list_price': f"{float(list_price or 0):.2f}",
                                'standard_price': f"{float(standard_price or 0):.2f}",
                                'qty_available': float(qty_available or 0),
                                'category': category or 'N/A',
                                'type': ptype,
                                'active': active,
                                'sale_ok': sale_ok,
                                'purchase_ok': purchase_ok,
                                'weight': float(weight or 0),
                                'volume': float(volume or 0)
                            })
                        
                        # Add supplier info for first few results
                        for item in result_data[:5]:
                            try:
                                product = self.env['product.product'].browse(item['id'])
                                supplier_info = product.seller_ids[0] if product.seller_ids else None
                                item['supplier'] = supplier_info.partner_id.name if supplier_info else 'No supplier'
                            except:
                                item['supplier'] = 'N/A'
                        
                        response = {
                            'success': True,
                            'model': 'product.product',
                            'query_type': 'product_search',
                            'query': f'Search for product: {product_name}',
                            'results': {
                                'count': len(result_data),
                                'records': result_data
                            },
                            'message': f"Found {len(result_data)} products matching '{product_name}'"
                        }
                        return json.dumps(response, indent=2)
                    else:
                        return json.dumps({
                            'success': False,
                            'message': f"No products found matching '{product_name}'",
                            'suggestions': [
                                'Try partial name search',
                                'Check spelling',
                                'Use product reference/code instead',
                                'Try "list products" to see all available products'
                            ]
                        }, indent=2)
                        
                except Exception as e:
                    return json.dumps({'error': f"Error searching products: {str(e)}"}, indent=2)
        
        # Inventory status and stock levels
        elif any(phrase in message_lower for phrase in ['inventory status', 'stock levels', 'warehouse', 'inventory report']):
            try:
                # Comprehensive inventory status query like MCP server
                query = """
                    SELECT 
                        pt.id,
                        pt.name,
                        COALESCE(SUM(CASE WHEN sl.usage = 'internal' THEN sq.quantity ELSE 0 END), 0) as qty_on_hand,
                        pt.list_price,
                        pt.standard_price,
                        pc.name as category,
                        sw.name as warehouse,
                        sl.complete_name as location,
                        pt.type,
                        pp.default_code
                    FROM product_template pt
                    JOIN product_product pp ON pp.product_tmpl_id = pt.id
                    LEFT JOIN stock_quant sq ON sq.product_id = pp.id
                    LEFT JOIN stock_location sl ON sq.location_id = sl.id
                    LEFT JOIN stock_warehouse sw ON sl.warehouse_id = sw.id
                    LEFT JOIN product_category pc ON pt.categ_id = pc.id
                    WHERE pt.type = 'product' AND pp.active = TRUE
                    GROUP BY pt.id, pt.name, pt.list_price, pt.standard_price, pc.name, 
                             sw.name, sl.complete_name, pt.type, pp.default_code
                    ORDER BY qty_on_hand ASC
                    LIMIT 100
                """
                
                self.env.cr.execute(query)
                raw_results = self.env.cr.fetchall()
                
                result_data = []
                total_inventory_value = 0
                zero_stock_count = 0
                low_stock_count = 0
                
                for row in raw_results:
                    (product_id, name, qty_on_hand, list_price, standard_price, 
                     category, warehouse, location, ptype, default_code) = row
                    
                    qty = float(qty_on_hand or 0)
                    price = float(list_price or 0)
                    total_inventory_value += qty * price
                    
                    if qty <= 0:
                        zero_stock_count += 1
                        status = 'Out of Stock'
                        urgency = 'CRITICAL'
                    elif qty <= 5:
                        low_stock_count += 1
                        status = 'Low Stock'
                        urgency = 'HIGH'
                    elif qty <= 10:
                        status = 'Reorder Soon'
                        urgency = 'MEDIUM'
                    else:
                        status = 'In Stock'
                        urgency = 'LOW'
                    
                    result_data.append({
                        'product_id': product_id,
                        'product_name': name,
                        'default_code': default_code or 'N/A',
                        'quantity_on_hand': qty,
                        'list_price': f"{price:.2f}",
                        'inventory_value': f"{(qty * price):.2f}",
                        'category': category or 'Uncategorized',
                        'warehouse': warehouse or 'Main Warehouse',
                        'location': location or 'Stock',
                        'status': status,
                        'urgency': urgency,
                        'type': ptype
                    })
                
                response = {
                    'success': True,
                    'model': 'product.template',
                    'query_type': 'inventory_status',
                    'query': 'Comprehensive inventory status',
                    'timestamp': fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'analytics': {
                        'total_products': len(result_data),
                        'total_inventory_value': f"{total_inventory_value:.2f}",
                        'out_of_stock': zero_stock_count,
                        'low_stock': low_stock_count,
                        'in_stock': len(result_data) - zero_stock_count - low_stock_count,
                        'avg_stock_value': f"{(total_inventory_value / len(result_data)):.2f}" if result_data else "0.00"
                    },
                    'alerts': [
                        f"🔴 {zero_stock_count} products are out of stock",
                        f"🟡 {low_stock_count} products have low stock",
                        f"💰 Total inventory value: ${total_inventory_value:.2f}"
                    ],
                    'message': f"Inventory Status: {len(result_data)} products analyzed, {zero_stock_count} out of stock, {low_stock_count} low stock"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching inventory status: {str(e)}"}, indent=2)
        
        return self._process_original_patterns(message)

    def _handle_hr_queries(self, message):
        """Handle HR and employee queries"""
        message_lower = message.lower()
        
        if 'employee' in message_lower:
            try:
                employees = self.env['hr.employee'].search([
                    ('active', '=', True)
                ], limit=50)
                
                result_data = []
                for employee in employees:
                    result_data.append({
                        'id': employee.id,
                        'name': employee.name,
                        'job_title': employee.job_title or 'N/A',
                        'department': employee.department_id.name if employee.department_id else 'N/A',
                        'manager': employee.parent_id.name if employee.parent_id else 'N/A',
                        'work_email': employee.work_email or 'N/A',
                        'work_phone': employee.work_phone or 'N/A',
                        'company': employee.company_id.name
                    })
                
                return json.dumps({
                    'success': True,
                    'model': 'hr.employee',
                    'query': 'Active employees',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} active employees"
                }, indent=2)
            except Exception as e:
                return json.dumps({'error': f"Error fetching employees: {str(e)}"}, indent=2)
        
        return self._process_original_patterns(message)

    def _handle_purchase_queries(self, message):
        """Handle purchase and supplier queries"""
        message_lower = message.lower()
        
        if 'confirmed purchase' in message_lower or 'purchase order' in message_lower:
            try:
                orders = self.env['purchase.order'].search([
                    ('state', 'in', ['purchase', 'done'])
                ], limit=50, order='date_order desc')
                
                result_data = []
                total_value = 0
                for order in orders:
                    total_value += order.amount_total
                    result_data.append({
                        'id': order.id,
                        'name': order.name,
                        'partner': order.partner_id.name,
                        'amount_total': f"{order.amount_total:.2f}",
                        'date_order': str(order.date_order),
                        'state': order.state,
                        'date_planned': str(order.date_planned) if order.date_planned else 'N/A'
                    })
                
                return json.dumps({
                    'success': True,
                    'model': 'purchase.order',
                    'query': 'Confirmed purchase orders',
                    'results': {
                        'count': len(result_data),
                        'total_value': f"{total_value:.2f}",
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} confirmed purchase orders worth ${total_value:.2f}"
                }, indent=2)
            except Exception as e:
                return json.dumps({'error': f"Error fetching purchase orders: {str(e)}"}, indent=2)
        
        return self._process_original_patterns(message)

    def _handle_project_queries(self, message):
        """Handle project and task queries"""
        message_lower = message.lower()
        
        if 'project' in message_lower:
            try:
                projects = self.env['project.project'].search([
                    ('active', '=', True)
                ], limit=50)
                
                result_data = []
                for project in projects:
                    task_count = len(project.task_ids)
                    result_data.append({
                        'id': project.id,
                        'name': project.name,
                        'partner': project.partner_id.name if project.partner_id else 'Internal',
                        'user': project.user_id.name if project.user_id else 'Unassigned',
                        'task_count': task_count,
                        'date_start': str(project.date_start) if project.date_start else 'N/A',
                        'date_end': str(project.date) if project.date else 'No deadline'
                    })
                
                return json.dumps({
                    'success': True,
                    'model': 'project.project',
                    'query': 'Active projects',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} active projects"
                }, indent=2)
            except Exception as e:
                return json.dumps({'error': f"Error fetching projects: {str(e)}"}, indent=2)
        
        return self._process_original_patterns(message)

    def _handle_website_queries(self, message):
        """Handle website and ecommerce queries"""
        message_lower = message.lower()
        
        if 'website' in message_lower:
            return json.dumps({
                'success': True,
                'type': 'website_info',
                'message': 'Website module provides web content management',
                'available_queries': [
                    'website pages',
                    'web analytics',
                    'online orders',
                    'website visitors'
                ],
                'note': 'Website queries require website module to be installed'
            }, indent=2)
        
        return self._process_original_patterns(message)

    def _handle_system_queries(self, message):
        """Handle system and configuration queries"""
        message_lower = message.lower()
        
        if 'user' in message_lower:
            try:
                users = self.env['res.users'].search([
                    ('active', '=', True)
                ], limit=20)
                
                result_data = []
                for user in users:
                    result_data.append({
                        'id': user.id,
                        'name': user.name,
                        'login': user.login,
                        'email': user.email or user.login,
                        'groups': [g.name for g in user.groups_id[:3]],  # Show first 3 groups
                        'company': user.company_id.name,
                        'last_login': str(user.login_date) if user.login_date else 'Never'
                    })
                
                return json.dumps({
                    'success': True,
                    'model': 'res.users',
                    'query': 'Active system users',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} active users"
                }, indent=2)
            except Exception as e:
                return json.dumps({'error': f"Error fetching users: {str(e)}"}, indent=2)
        
        return self._process_original_patterns(message)

    def _handle_manufacturing_queries(self, message):
        """Handle manufacturing and MRP queries"""
        message_lower = message.lower()
        
        if 'manufacturing' in message_lower or 'mrp' in message_lower:
            return json.dumps({
                'success': True,
                'type': 'manufacturing_info', 
                'message': 'Manufacturing module manages production orders and BOMs',
                'available_queries': [
                    'production orders',
                    'manufacturing orders',
                    'bill of materials',
                    'work centers'
                ],
                'note': 'Manufacturing queries require MRP module to be installed'
            }, indent=2)
        
        return self._process_original_patterns(message)

    def _get_enhanced_suggestions(self):
        """Get enhanced suggestions with comprehensive addon coverage"""
        return json.dumps({
            'success': False,
            'message': '🚀 I can help you with comprehensive Odoo queries across all modules!',
            'categories': {
                '💰 Accounting & Finance': [
                    'show unpaid invoices',
                    'list vendor bills this month', 
                    'payment analytics'
                ],
                '🛒 Sales & CRM': [
                    'show draft quotations',
                    'list confirmed sales orders',
                    'find hot leads',
                    'sales analytics'
                ],
                '📦 Inventory & Products': [
                    'show products with low stock',
                    'find product [name]',
                    'inventory analytics',
                    'list product categories'
                ],
                '👥 HR & Employees': [
                    'list employees',
                    'show IT department staff',
                    'find employee [name]'
                ],
                '🚚 Purchase & Suppliers': [
                    'show confirmed purchase orders',
                    'list suppliers',
                    'find vendor [name]'
                ],
                '📋 Projects & Tasks': [
                    'show active projects',
                    'list my tasks',
                    'project analytics'
                ],
                '🏢 Addons & System': [
                    'list all addons',
                    'addon information [name]',
                    'system users'
                ]
            },
            'examples': [
                '🔍 "find product Laptop"',
                '📊 "sales analytics"', 
                '💰 "show unpaid invoices"',
                '🏢 "addon crm"',
                '👥 "list employees"'
            ],
            'help': 'Ask specific questions about any Odoo data and get comprehensive, structured responses!'
        }, indent=2)

    def _process_original_patterns(self, message):
        """Continue with original pattern processing"""
        message_lower = message.lower().strip()
        
        # Confirmed purchase orders (original logic)
        if any(phrase in message_lower for phrase in ['confirmed purchase', 'purchase order', 'approved purchase']):
            try:
                orders = self.env['purchase.order'].search([
                    ('state', 'in', ['purchase', 'done'])  # Confirmed states
                ], limit=50, order='date_order desc')
                
                result_data = []
                for order in orders:
                    result_data.append({
                        'id': order.id,
                        'name': order.name,
                        'partner_id': {
                            'id': order.partner_id.id,
                            'name': order.partner_id.name
                        },
                        'amount_total': f"{order.amount_total:.2f}",
                        'date_order': str(order.date_order),
                        'state': order.state,
                        'receipt_reminder_email': getattr(order, 'receipt_reminder_email', False)
                    })
                
                response = {
                    'success': True,
                    'model': 'purchase.order',
                    'query': 'Confirmed purchase orders',
                    'results': {
                        'count': len(result_data),
                        'records': result_data
                    },
                    'message': f"Found {len(result_data)} confirmed purchase orders"
                }
                return json.dumps(response, indent=2)
                
            except Exception as e:
                return json.dumps({'error': f"Error fetching purchase orders: {str(e)}"}, indent=2)
        
        # Default enhanced suggestions
        return self._get_enhanced_suggestions()

    def _get_top_customers(self, orders):
        """Get top customers from sales orders"""
        customer_totals = {}
        for order in orders:
            partner = order.partner_id
            if partner.id not in customer_totals:
                customer_totals[partner.id] = {'name': partner.name, 'total': 0, 'orders': 0}
            customer_totals[partner.id]['total'] += order.amount_total
            customer_totals[partner.id]['orders'] += 1
        
        # Sort by total amount and return top 5
        sorted_customers = sorted(customer_totals.values(), key=lambda x: x['total'], reverse=True)[:5]
        return [{'name': c['name'], 'total': f"{c['total']:.2f}", 'orders': c['orders']} for c in sorted_customers]


class MCPServerConfig(models.Model):
    _name = 'mcp.server.config'
    _description = 'MCP Server Configuration'

    name = fields.Char(string='Server Name', required=True)
    command = fields.Char(string='Command')
    args = fields.Text(string='Arguments (JSON format)')
    server_type = fields.Selection([
        ('stdio', 'STDIO'),
        ('sse', 'SSE')
    ], string='Server Type', default='stdio')
    active = fields.Boolean(string='Active', default=True)
    client_config_id = fields.Many2one('mcp.client.config', string='Client Configuration')

    def get_args_list(self):
        """Convert JSON string args to Python list"""
        if self.args:
            try:
                return json.loads(self.args)
            except json.JSONDecodeError:
                return []
        return []


class MCPClientConfig(models.Model):
    _name = 'mcp.client.config'
    _description = 'MCP Client Configuration'

    name = fields.Char(string='Configuration Name', required=True)
    license_key = fields.Char(string='License Key')
    server_ids = fields.One2many('mcp.server.config', 'client_config_id', string='MCP Servers')
    
    # Database Configuration
    domain_name = fields.Char(string='Domain Name')
    db_host = fields.Char(string='Database Host')
    db_name = fields.Char(string='Database Name')
    db_user = fields.Char(string='Database User')
    db_password = fields.Char(string='Database Password')
    db_port = fields.Integer(string='Database Port')
    username = fields.Char(string='Odoo Username')
    password = fields.Char(string='Odoo Password')





class MCPClient(models.Model):
    _name = 'mcp.client'
    _description = 'MCP Client'

    name = fields.Char(string='Client Name', required=True)
    config_id = fields.Many2one('mcp.client.config', string='Configuration')
    state = fields.Selection([
        ('disconnected', 'Disconnected'),
        ('connecting', 'Connecting'),
        ('connected', 'Connected'),
        ('error', 'Error')
    ], string='State', default='disconnected')
    
    def _init_mcp_session_data(self):
        """Initialize MCP session data (called when needed)"""
        if not hasattr(self, '_sessions'):
            self._sessions = {}
            self._server_connections = {}
            self._tool_to_server_mapping = {}
            self._exit_stack = AsyncExitStack()
            self._connected_servers = []

    @api.model
    def create_client_instance(self, config_id):
        """Create and return an MCP client instance"""
        if not MCP_AVAILABLE:
            raise UserError("MCP dependencies are not installed. Please run: pip install -r requirements.txt")
        
        try:
            config = self.env['mcp.client.config'].browse(config_id)
            if not config.exists():
                raise UserError("Configuration not found")
            
            # Initialize session data for this instance
            self._init_mcp_session_data()
            
            # Create client instance with configuration
            client = MCPClientPython(config, self.env)
            return client
        except Exception as e:
            raise UserError(f"Failed to create MCP client: {str(e)}")

    @api.model
    def check_dependencies(self):
        """Check if MCP dependencies are installed"""
        return MCP_AVAILABLE

    @api.model
    def get_dependency_status(self):
        """Get status of all dependencies"""
        status = {
            'mcp_available': MCP_AVAILABLE,
            'dependencies': []
        }
        
        dependencies = [
            'mcp',
            'openai', 
            'fastapi',
            'psycopg2',
            'websockets'
        ]
        
        for dep in dependencies:
            try:
                __import__(dep.replace('-', '_'))
                status['dependencies'].append({'name': dep, 'installed': True})
            except ImportError:
                status['dependencies'].append({'name': dep, 'installed': False})
        
        return status

    def _auto_configure_with_current_db(self):
        """Auto-configure MCP client with current Odoo database connection"""
        try:
            cr = self.env.cr
            
            # Get current connection info
            db_name = cr.dbname
            
            # Get connection details if available
            try:
                if hasattr(cr, '_cnx') and hasattr(cr._cnx, 'info'):
                    db_host = cr._cnx.info.host or 'localhost'
                    db_port = cr._cnx.info.port or 5432
                    db_user = cr._cnx.info.user or 'odoo'
                else:
                    # Fallback defaults
                    db_host = 'localhost'
                    db_port = 5432
                    db_user = 'odoo'
            except:
                db_host = 'localhost'
                db_port = 5432
                db_user = 'odoo'
            
            # Create or update background MCP configuration
            existing_config = self.env['mcp.client.config'].search([
                ('name', '=', 'Background AI Agent Config')
            ], limit=1)
            
            config_values = {
                'name': 'Background AI Agent Config',
                'db_name': db_name,
                'db_host': db_host,
                'db_port': db_port,
                'db_user': db_user,
                'username': self.env.user.login,
            }
            
            if existing_config:
                existing_config.write(config_values)
                config = existing_config
            else:
                config = self.env['mcp.client.config'].create(config_values)
            
            # Set as default configuration in system parameters
            self.env['ir.config_parameter'].sudo().set_param(
                'odoo_turbo_ai_agent.background_mcp_config_id', 
                config.id
            )
            
            _logger.info(f"Auto-configured background MCP for database: {db_name}")
            return config
            
        except Exception as e:
            _logger.error(f"Failed to auto-configure MCP: {str(e)}")
            return False

    def process_message_directly(self, message: str, config_id=None):
        """Process message directly using enhanced pattern matching and current Odoo context"""
        try:
            # Use the existing direct processing logic but with current DB context
            result = self._process_message_direct(message)
            
            # If no result from patterns, try current database context queries
            if not result or result == "No specific information found.":
                result = self._execute_odoo_context_query(message)
            
            return result
            
        except Exception as e:
            _logger.error(f"Error in direct message processing: {str(e)}")
            return None

    def _process_message_direct(self, message: str):
        """Enhanced direct message processing with comprehensive addon coverage"""
        message_lower = message.lower().strip()
        
        # Basic query patterns
        if any(phrase in message_lower for phrase in ['user', 'employee', 'staff']):
            return self._get_user_information(message_lower)
        elif any(phrase in message_lower for phrase in ['customer', 'partner', 'contact']):
            return self._get_partner_information(message_lower)
        elif any(phrase in message_lower for phrase in ['company', 'organization']):
            return self._get_company_information()
        elif any(phrase in message_lower for phrase in ['sale', 'order', 'revenue']):
            return self._get_sales_information(message_lower)
        else:
            return "No specific information found."

    def _execute_odoo_context_query(self, message):
        """Execute queries using current Odoo database context"""
        try:
            message_lower = message.lower().strip()
            
            # Enhanced query patterns using current environment
            if any(phrase in message_lower for phrase in ['user', 'employee', 'staff']):
                return self._get_user_information(message_lower)
            elif any(phrase in message_lower for phrase in ['customer', 'partner', 'contact']):
                return self._get_partner_information(message_lower)
            elif any(phrase in message_lower for phrase in ['company', 'organization']):
                return self._get_company_information()
            elif any(phrase in message_lower for phrase in ['sale', 'order', 'revenue']):
                return self._get_sales_information(message_lower)
            else:
                return None
                
        except Exception as e:
            _logger.error(f"Error executing Odoo context query: {str(e)}")
            return None

    def _get_user_information(self, query):
        """Get user/employee information from current Odoo instance"""
        try:
            if 'count' in query or 'total' in query or 'how many' in query:
                user_count = self.env['res.users'].search_count([])
                return f"📊 **User Statistics**\n\nTotal users in system: **{user_count}**"
            elif 'list' in query or 'show' in query:
                users = self.env['res.users'].search([], limit=10)
                user_list = [f"• {user.name} ({user.login})" for user in users]
                return f"👥 **System Users** (showing first 10):\n\n" + "\n".join(user_list)
            else:
                current_user = self.env.user
                return f"👤 **Current User**: {current_user.name}\n📧 **Email**: {current_user.email}\n🏢 **Company**: {current_user.company_id.name}"
        except Exception as e:
            return f"Error retrieving user information: {str(e)}"

    def _get_partner_information(self, query):
        """Get partner/customer information"""
        try:
            if 'count' in query or 'total' in query:
                partner_count = self.env['res.partner'].search_count([('is_company', '=', True)])
                return f"🏢 **Customer/Partner Statistics**\n\nTotal partners: **{partner_count}**"
            else:
                partners = self.env['res.partner'].search([('is_company', '=', True)], limit=5)
                partner_list = [f"• {partner.name}" for partner in partners]
                return f"🤝 **Business Partners** (showing first 5):\n\n" + "\n".join(partner_list)
        except Exception as e:
            return f"Error retrieving partner information: {str(e)}"

    def _get_company_information(self):
        """Get current company information"""
        try:
            company = self.env.company
            return f"""🏢 **Company Information**

**Name**: {company.name}
**Currency**: {company.currency_id.name}
**Country**: {company.country_id.name if company.country_id else 'Not set'}
**Email**: {company.email or 'Not set'}
**Phone**: {company.phone or 'Not set'}
"""
        except Exception as e:
            return f"Error retrieving company information: {str(e)}"

    def _get_sales_information(self, query):
        """Get sales information"""
        try:
            if 'count' in query or 'total' in query:
                order_count = self.env['sale.order'].search_count([])
                return f"💰 **Sales Statistics**\n\nTotal sales orders: **{order_count}**"
            else:
                orders = self.env['sale.order'].search([], limit=5, order='create_date desc')
                order_list = [f"• {order.name} - {order.partner_id.name} ({order.amount_total} {order.currency_id.name})" for order in orders]
                return f"📈 **Recent Sales Orders** (last 5):\n\n" + "\n".join(order_list)
        except Exception as e:
            return f"Error retrieving sales information: {str(e)}"

    @api.model
    def process_prompt(self, prompt, config_id=None):
        """Process a prompt using the MCP client with Odoo tools"""
        try:
            # Get or create default config if none provided
            if not config_id:
                config = self.env['mcp.client.config'].search([], limit=1)
                if not config:
                    return "Error: No MCP client configuration found. Please create one first."
                config_id = config.id
            
            # Create client instance
            client = MCPClientPython(self.env['mcp.client.config'].browse(config_id), self.env)
            
            # Process the prompt synchronously
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(client.process_message(prompt))
                return result
            finally:
                loop.close()
                
        except Exception as e:
            _logger.error(f"Error processing prompt: {e}")
            return f"Error processing prompt: {str(e)}"

    @api.model
    def list_active_products_direct(self, limit=100):
        """Direct method to list active products without using MCP/OpenAI"""
        try:
            client = MCPClientPython(None, self.env)
            result = client._handle_list_active_products(limit=limit)
            return result
        except Exception as e:
            _logger.error(f"Error listing products directly: {e}")
            return f"Error listing products directly: {str(e)}"

    @api.model 
    def process_query_direct(self, query):
        """Direct query processing without async - for immediate use"""
        try:
            client = MCPClientPython(None, self.env)
            result = client._process_message_direct(query)
            return result
        except Exception as e:
            _logger.error(f"Error processing query directly: {e}")
            return json.dumps({'error': f"Error processing query: {str(e)}"}, indent=2)


class MCPClientPython:
    """Python MCP Client implementation for Odoo integration"""
    
    def __init__(self, config, env=None):
        self.config = config
        self.env = env
        self.sessions = {}
        self.server_connections = {}
        self.tool_to_server_mapping = {}
        self.exit_stack = AsyncExitStack()
        self.connected_servers = []
        
        # Initialize OpenAI client if API key is available
        if self.env:
            api_key = self.env['ir.config_parameter'].sudo().get_param('odoo_turbo_ai_agent.openapi_api_key')
            if api_key and MCP_AVAILABLE:
                self.llm_client = AsyncOpenAI(api_key=api_key)
            else:
                self.llm_client = None
        else:
            self.llm_client = None
        
        # Register built-in Odoo tools
        self._register_odoo_tools()
    
    def _register_odoo_tools(self):
        """Register built-in Odoo tools for MCP client"""
        self.odoo_tools = {
            'list_active_products': {
                'name': 'list_active_products',
                'description': 'List all active products in the Odoo database',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'limit': {
                            'type': 'integer',
                            'description': 'Maximum number of products to return (default: 100)',
                            'default': 100
                        },
                        'fields': {
                            'type': 'array',
                            'items': {'type': 'string'},
                            'description': 'Fields to include in the response (default: name, default_code, list_price)',
                            'default': ['name', 'default_code', 'list_price']
                        }
                    }
                },
                'handler': self._handle_list_active_products
            },
            'search_products': {
                'name': 'search_products',
                'description': 'Search for products by name or reference',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'search_term': {
                            'type': 'string',
                            'description': 'Search term to find products'
                        },
                        'limit': {
                            'type': 'integer',
                            'description': 'Maximum number of products to return (default: 50)',
                            'default': 50
                        }
                    },
                    'required': ['search_term']
                },
                'handler': self._handle_search_products
            },
            'get_product_details': {
                'name': 'get_product_details',
                'description': 'Get detailed information about a specific product',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'product_id': {
                            'type': 'integer',
                            'description': 'ID of the product to get details for'
                        }
                    },
                    'required': ['product_id']
                },
                'handler': self._handle_get_product_details
            },
            'find_product_by_name': {
                'name': 'find_product_by_name',
                'description': 'Find a specific product by its exact name or partial name match',
                'parameters': {
                    'type': 'object',
                    'properties': {
                        'product_name': {
                            'type': 'string',
                            'description': 'Name of the product to find (supports partial matching)'
                        },
                        'exact_match': {
                            'type': 'boolean',
                            'description': 'Whether to use exact matching or partial matching (default: false)',
                            'default': False
                        }
                    },
                    'required': ['product_name']
                },
                'handler': self._handle_find_product_by_name
            }
        }

    def _handle_list_active_products(self, **kwargs):
        """Handler for listing active products"""
        if not self.env:
            return "Error: No Odoo environment available"
        
        try:
            limit = kwargs.get('limit', 100)
            fields = kwargs.get('fields', ['name', 'default_code', 'list_price'])
            
            # Ensure we always include id and active fields
            if 'id' not in fields:
                fields.append('id')
            if 'active' not in fields:
                fields.append('active')
            
            # Query active products
            products = self.env['product.product'].search([('active', '=', True)], limit=limit)
            
            # Format the response
            product_list = []
            for product in products:
                product_data = {}
                for field in fields:
                    value = getattr(product, field, None)
                    if field == 'list_price' and value:
                        product_data[field] = f"{value:.2f}"
                    else:
                        product_data[field] = value or "N/A"
                product_list.append(product_data)
            
            response = {
                'total_count': len(product_list),
                'products': product_list,
                'message': f"Found {len(product_list)} active products"
            }
            
            return json.dumps(response, indent=2)
            
        except Exception as e:
            _logger.error(f"Error listing active products: {e}")
            return f"Error listing active products: {str(e)}"
    
    def _handle_search_products(self, **kwargs):
        """Handler for searching products"""
        if not self.env:
            return "Error: No Odoo environment available"
        
        try:
            search_term = kwargs.get('search_term', '')
            limit = kwargs.get('limit', 50)
            
            if not search_term:
                return "Error: Search term is required"
            
            # Search in name and default_code fields
            domain = [
                ('active', '=', True),
                '|',
                ('name', 'ilike', search_term),
                ('default_code', 'ilike', search_term)
            ]
            
            products = self.env['product.product'].search(domain, limit=limit)
            
            product_list = []
            for product in products:
                product_data = {
                    'id': product.id,
                    'name': product.name or "N/A",
                    'default_code': product.default_code or "N/A",
                    'list_price': f"{product.list_price:.2f}" if product.list_price else "0.00",
                    'categ_id': product.categ_id.name if product.categ_id else "N/A"
                }
                product_list.append(product_data)
            
            response = {
                'search_term': search_term,
                'total_count': len(product_list),
                'products': product_list,
                'message': f"Found {len(product_list)} products matching '{search_term}'"
            }
            
            return json.dumps(response, indent=2)
            
        except Exception as e:
            _logger.error(f"Error searching products: {e}")
            return f"Error searching products: {str(e)}"
    
    def _handle_get_product_details(self, **kwargs):
        """Handler for getting detailed product information"""
        if not self.env:
            return "Error: No Odoo environment available"
        
        try:
            product_id = kwargs.get('product_id')
            
            if not product_id:
                return "Error: Product ID is required"
            
            product = self.env['product.product'].browse(product_id)
            
            if not product.exists():
                return f"Error: Product with ID {product_id} not found"
            
            product_data = {
                'id': product.id,
                'name': product.name or "N/A",
                'default_code': product.default_code or "N/A",
                'list_price': f"{product.list_price:.2f}" if product.list_price else "0.00",
                'standard_price': f"{product.standard_price:.2f}" if product.standard_price else "0.00",
                'categ_id': product.categ_id.name if product.categ_id else "N/A",
                'uom_id': product.uom_id.name if product.uom_id else "N/A",
                'active': product.active,
                'sale_ok': product.sale_ok,
                'purchase_ok': product.purchase_ok,
                'type': product.type,
                'description': product.description or "N/A",
                'description_sale': product.description_sale or "N/A",
                'qty_available': product.qty_available,
                'virtual_available': product.virtual_available
            }
            
            response = {
                'product': product_data,
                'message': f"Details for product: {product.name}"
            }
            
            return json.dumps(response, indent=2)
            
        except Exception as e:
            _logger.error(f"Error getting product details: {e}")
            return f"Error getting product details: {str(e)}"
    
    def _handle_find_product_by_name(self, **kwargs):
        """Handler for finding a product by name"""
        if not self.env:
            return "Error: No Odoo environment available"
        
        try:
            product_name = kwargs.get('product_name', '').strip()
            exact_match = kwargs.get('exact_match', False)
            
            if not product_name:
                return "Error: Product name is required"
            
            # Build search domain
            if exact_match:
                domain = [('active', '=', True), ('name', '=', product_name)]
            else:
                domain = [('active', '=', True), ('name', 'ilike', product_name)]
            
            products = self.env['product.product'].search(domain, limit=10)
            
            if not products:
                # Try searching in default_code if no match in name
                if exact_match:
                    domain = [('active', '=', True), ('default_code', '=', product_name)]
                else:
                    domain = [('active', '=', True), ('default_code', 'ilike', product_name)]
                products = self.env['product.product'].search(domain, limit=10)
            
            if not products:
                return json.dumps({
                    'error': f"No products found matching '{product_name}'",
                    'search_term': product_name,
                    'suggestions': 'Try using a partial name or check the spelling'
                }, indent=2)
            
            # If only one product found, return detailed info
            if len(products) == 1:
                product = products[0]
                product_data = {
                    'id': product.id,
                    'name': product.name or "N/A",
                    'default_code': product.default_code or "N/A",
                    'list_price': f"{product.list_price:.2f}" if product.list_price else "0.00",
                    'standard_price': f"{product.standard_price:.2f}" if product.standard_price else "0.00",
                    'categ_id': product.categ_id.name if product.categ_id else "N/A",
                    'uom_id': product.uom_id.name if product.uom_id else "N/A",
                    'active': product.active,
                    'sale_ok': product.sale_ok,
                    'purchase_ok': product.purchase_ok,
                    'type': product.type,
                    'description': product.description or "N/A",
                    'description_sale': product.description_sale or "N/A",
                    'qty_available': product.qty_available,
                    'virtual_available': product.virtual_available,
                    'barcode': product.barcode or "N/A"
                }
                
                response = {
                    'found': True,
                    'product': product_data,
                    'message': f"Found product: {product.name}",
                    'search_term': product_name
                }
            else:
                # Multiple products found, return list
                product_list = []
                for product in products:
                    product_data = {
                        'id': product.id,
                        'name': product.name or "N/A",
                        'default_code': product.default_code or "N/A",
                        'list_price': f"{product.list_price:.2f}" if product.list_price else "0.00",
                        'categ_id': product.categ_id.name if product.categ_id else "N/A"
                    }
                    product_list.append(product_data)
                
                response = {
                    'found': True,
                    'multiple_results': True,
                    'count': len(product_list),
                    'products': product_list,
                    'message': f"Found {len(product_list)} products matching '{product_name}'",
                    'search_term': product_name
                }
            
            return json.dumps(response, indent=2)
            
        except Exception as e:
            _logger.error(f"Error finding product by name: {e}")
            return f"Error finding product by name: {str(e)}"

    async def connect_to_server(self, server_name: str):
        """Connect to an MCP server using its configuration name"""
        server_config = self.config.server_ids.filtered(lambda s: s.name == server_name)
        if not server_config:
            raise ValueError(f"Server '{server_name}' not found in configuration")
        
        if server_config.server_type == 'stdio' and server_config.command:
            server_params = StdioServerParameters(
                command=server_config.command,
                args=server_config.get_args_list()
            )
            
            try:
                stdio_transport = await self.exit_stack.enter_async_context(
                    stdio_client(server_params)
                )
                read, write = stdio_transport
                session = await self.exit_stack.enter_async_context(
                    ClientSession(read, write)
                )
                
                await session.initialize()
                self.sessions[server_name] = session
                self.connected_servers.append(server_name)
                
                # Map tools to server
                result = await session.list_tools()
                for tool in result.tools:
                    self.tool_to_server_mapping[tool.name] = server_name
                    
                return True
                
            except Exception as e:
                print(f"Failed to connect to server '{server_name}': {e}")
                return False
        
        return False

    async def connect_to_multiple_servers(self, server_names: List[str]):
        """Connect to multiple MCP servers"""
        connection_results = []
        for server_name in server_names:
            result = await self.connect_to_server(server_name)
            connection_results.append((server_name, result))
        return connection_results

    async def process_message(self, message: str, model: str = "gpt-4-turbo"):
        """Process a message using AI to generate and execute database queries"""
        if not self.llm_client:
            return "Error: OpenAI client not initialized. Please check your API key configuration."
        
        try:
            # Send user prompt to AI to get query instructions
            query_instructions = await self._get_query_instructions_from_ai(message)
            
            # Execute the query based on AI instructions
            if query_instructions:
                return self._execute_query_instructions(query_instructions)
            else:
                return "I couldn't understand your request. Please try rephrasing your question about products."
            
        except Exception as e:
            _logger.error(f"Error processing message: {e}")
            return f"Error processing message: {str(e)}"
    
    async def _get_query_instructions_from_ai(self, user_message: str):
        """Get structured query instructions from AI with comprehensive Odoo knowledge"""
        system_prompt = """You are an expert Odoo ERP database assistant with comprehensive knowledge of all modules.

CORE ODOO MODELS WITH DETAILED FIELD INFORMATION:

1. SALES ORDERS (sale.order):
   States: 'draft' (Quotation), 'sent' (Quotation Sent), 'sale' (Sales Order), 'cancel' (Cancelled)
   Invoice Status: 'upselling', 'invoiced', 'to invoice', 'no'
   Key Fields: name, partner_id, amount_total, amount_untaxed, date_order, validity_date, state, invoice_status
   Examples: "show draft quotations", "list confirmed sales orders", "find cancelled orders above $1000"

2. PURCHASE ORDERS (purchase.order):
   States: 'draft', 'sent', 'to approve', 'purchase', 'done', 'cancel'
   Key Fields: name, partner_id, amount_total, date_order, date_planned, state, invoice_status
   Examples: "show pending purchase orders", "list approved POs this month"

3. INVOICES & BILLS (account.move):
   Types: 'out_invoice' (Customer Invoice), 'in_invoice' (Vendor Bill), 'out_refund' (Customer Credit Note), 'in_refund' (Vendor Credit Note)
   States: 'draft', 'posted', 'cancel'
   Payment States: 'not_paid', 'in_payment', 'paid', 'partial', 'reversed'
   Key Fields: name, partner_id, amount_total, amount_residual, invoice_date, payment_state, move_type, state
   Examples: "show unpaid customer invoices", "list vendor bills this week", "find credit notes"

4. PRODUCTS (product.product):
   Types: 'consu' (Consumable), 'service' (Service), 'product' (Storable Product)
   Key Fields: name, default_code, list_price, standard_price, categ_id, type, qty_available, virtual_available
   Examples: "find products under $50", "show low stock items", "list service products"

5. CUSTOMERS/SUPPLIERS (res.partner):
   Key Fields: name, email, phone, street, city, country_id, is_company, category_id
   Examples: "show customers from USA", "list suppliers", "find partners with gmail"

6. EMPLOYEES (hr.employee):
   Key Fields: name, work_email, job_title, department_id, manager_id, active, work_phone
   Examples: "list IT department employees", "show managers", "find employee John"

7. PROJECTS (project.project):
   Key Fields: name, partner_id, user_id, date_start, date, active, stage_id
   Examples: "show active projects", "list projects for customer ABC"

8. TASKS (project.task):
   Key Fields: name, project_id, user_ids, stage_id, date_deadline, priority, active
   Examples: "show my overdue tasks", "list high priority tasks"

9. LEADS/OPPORTUNITIES (crm.lead):
   Types: 'lead', 'opportunity'
   Key Fields: name, partner_id, user_id, stage_id, expected_revenue, probability, date_deadline
   Examples: "show hot leads", "list my opportunities"

10. INVENTORY/STOCK (stock.picking):
    Types: 'incoming' (Receipts), 'outgoing' (Delivery Orders), 'internal' (Internal Transfers)
    States: 'draft', 'waiting', 'confirmed', 'assigned', 'done', 'cancel'
    Key Fields: name, partner_id, picking_type_id, state, scheduled_date, date_done
    Examples: "show today's deliveries", "list pending receipts"

11. INVENTORY QUANTITIES (stock.quant):
    Key Fields: product_id, location_id, quantity, available_quantity, lot_id
    Examples: "show stock levels", "find products with zero stock"

RESPONSE FORMAT - ALWAYS INCLUDE DETAILED STRUCTURE:
{
  "model": "sale.order",
  "operation": "search",
  "domain": [["state", "=", "draft"], ["amount_total", ">", 1000]],
  "fields": ["name", "partner_id", "amount_total", "date_order", "state"],
  "limit": 50,
  "order": "date_order desc",
  "details": {
    "total_fields": ["name", "partner_id", "amount_total", "amount_untaxed", "state", "date_order", "validity_date", "invoice_status"],
    "relationships": {
      "partner_id": "res.partner (Customer)",
      "order_line": "sale.order.line (Order Lines)"
    },
    "available_states": ["draft (Quotation)", "sent (Quotation Sent)", "sale (Sales Order)", "cancel (Cancelled)"],
    "common_filters": [
      "state = 'draft' (Draft quotations)",
      "state = 'sale' (Confirmed orders)", 
      "amount_total > 1000 (Orders above $1000)",
      "date_order >= '2025-01-01' (This year's orders)"
    ]
  },
  "suggestions": [
    "Try: 'show confirmed sales orders this month'",
    "Try: 'list quotations above $500'",
    "Try: 'find cancelled orders from customer ABC'"
  ],
  "help": "Sales Order states: draft→sent→sale (or cancel). Use amount_total for filtering by value."
}

ALWAYS provide comprehensive details, suggestions, and help information in your responses."""

        try:
            response = await self.llm_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ]
                # Note: temperature parameter removed as not supported by this model
            )
            
            # Log token usage per message
            if hasattr(response, 'usage') and response.usage:
                _logger.info(f"OpenAI Token Usage - Prompt: {response.usage.prompt_tokens}, "
                           f"Completion: {response.usage.completion_tokens}, "
                           f"Total: {response.usage.total_tokens}, "
                           f"Model: gpt-3.5-turbo, "
                           f"Message: {user_message[:100]}...")
            
            ai_response = response.choices[0].message.content.strip()
            
            try:
                import json
                query_instructions = json.loads(ai_response)
                _logger.info(f"AI generated detailed query: {query_instructions}")
                return query_instructions
            except json.JSONDecodeError:
                _logger.warning(f"AI response was not valid JSON: {ai_response}")
                return None
                
        except Exception as e:
            _logger.error(f"Error getting query instructions from AI: {e}")
            return None
    
    def _execute_query_instructions(self, instructions):
        """Execute universal query instructions with detailed, structured responses"""
        try:
            model_name = instructions.get('model')
            operation = instructions.get('operation', 'search')
            domain = instructions.get('domain', [])
            fields = instructions.get('fields', [])
            limit = instructions.get('limit', 50)
            order = instructions.get('order', 'id desc')
            
            if not model_name:
                return json.dumps({"error": "No model specified"}, indent=2)
            
            # Security check - ensure model exists and is accessible
            try:
                model = self.env[model_name]
            except KeyError:
                return json.dumps({"error": f"Model '{model_name}' not found or not accessible"}, indent=2)
            
            # Execute the query based on operation
            if operation == 'search':
                records = model.search(domain, limit=limit, order=order)
                
                # If no specific fields requested, get comprehensive ones
                if not fields:
                    fields = self._get_comprehensive_fields(model_name)
                
                # Build detailed response data
                record_list = []
                for record in records:
                    record_data = {'id': record.id}
                    for field in fields:
                        try:
                            value = getattr(record, field, None)
                            # Handle different field types with proper formatting
                            if hasattr(value, 'name') and hasattr(value, 'id'):  # Many2one field
                                record_data[field] = {
                                    'id': value.id,
                                    'name': value.name,
                                    'display_name': value.display_name if hasattr(value, 'display_name') else value.name
                                }
                            elif hasattr(value, 'mapped'):  # One2many/Many2many field
                                record_data[field] = [{'id': r.id, 'name': r.name} for r in value[:5]]  # Limit to 5 for performance
                            elif isinstance(value, (int, float)):
                                record_data[field] = value
                            elif isinstance(value, str):
                                record_data[field] = value
                            elif isinstance(value, bool):
                                record_data[field] = value
                            elif value is None:
                                record_data[field] = None
                            else:
                                record_data[field] = str(value)
                        except Exception as field_error:
                            record_data[field] = f"Error: {str(field_error)}"
                    
                    # Add computed display fields
                    record_data['display_name'] = getattr(record, 'display_name', record_data.get('name', f"Record {record.id}"))
                    record_list.append(record_data)
                
                # Get total count for pagination info
                total_count = model.search_count(domain)
                
                response = {
                    'success': True,
                    'model': model_name,
                    'operation': operation,
                    'query_summary': {
                        'domain': domain,
                        'fields_requested': fields,
                        'limit': limit,
                        'order': order
                    },
                    'results': {
                        'count': len(record_list),
                        'total_available': total_count,
                        'showing': f"Showing {len(record_list)} of {total_count} records",
                        'records': record_list
                    },
                    'metadata': {
                        'model_info': self._get_model_metadata(model_name),
                        'available_fields': self._get_comprehensive_fields(model_name),
                        'common_filters': self._get_common_filters(model_name)
                    }
                }
                
                # Add AI instructions if available
                if 'details' in instructions:
                    response['ai_details'] = instructions['details']
                if 'suggestions' in instructions:
                    response['suggestions'] = instructions['suggestions']
                if 'help' in instructions:
                    response['help'] = instructions['help']
                
            elif operation == 'count':
                count = model.search_count(domain)
                response = {
                    'success': True,
                    'model': model_name,
                    'operation': operation,
                    'count': count,
                    'domain': domain,
                    'summary': f"Found {count} {model_name.replace('_', ' ').replace('.', ' ')} records matching the criteria"
                }
                
            elif operation == 'read':
                if domain:
                    records = model.search(domain, limit=limit)
                    if not fields:
                        fields = self._get_comprehensive_fields(model_name)
                    record_data = records.read(fields)
                else:
                    record_data = []
                
                response = {
                    'success': True,
                    'model': model_name,
                    'operation': operation,
                    'records': record_data,
                    'count': len(record_data),
                    'fields': fields
                }
            
            else:
                response = {
                    'error': f"Unsupported operation: {operation}",
                    'supported_operations': ['search', 'count', 'read']
                }
            
            return json.dumps(response, indent=2, default=str)
            
        except Exception as e:
            _logger.error(f"Error executing universal query: {e}")
            return json.dumps({
                'error': f"Query execution failed: {str(e)}",
                'instructions': instructions
            }, indent=2)
    
    def _get_comprehensive_fields(self, model_name):
        """Get comprehensive field lists for detailed responses"""
        comprehensive_fields_map = {
            'res.partner': ['name', 'email', 'phone', 'mobile', 'is_company', 'street', 'city', 'country_id', 'category_id'],
            'product.product': ['name', 'default_code', 'list_price', 'standard_price', 'qty_available', 'virtual_available', 'categ_id', 'type', 'sale_ok', 'purchase_ok'],
            'sale.order': ['name', 'partner_id', 'amount_total', 'amount_untaxed', 'state', 'date_order', 'validity_date', 'invoice_status', 'user_id', 'team_id'],
            'purchase.order': ['name', 'partner_id', 'amount_total', 'amount_untaxed', 'state', 'date_order', 'date_planned', 'invoice_status', 'user_id'],
            'account.move': ['name', 'partner_id', 'amount_total', 'amount_residual', 'invoice_date', 'payment_state', 'move_type', 'state', 'ref', 'journal_id'],
            'stock.picking': ['name', 'partner_id', 'picking_type_id', 'state', 'scheduled_date', 'date_done', 'origin', 'location_id', 'location_dest_id'],
            'hr.employee': ['name', 'work_email', 'work_phone', 'job_title', 'department_id', 'manager_id', 'active', 'company_id'],
            'project.project': ['name', 'partner_id', 'user_id', 'date_start', 'date', 'active', 'stage_id', 'task_count'],
            'project.task': ['name', 'project_id', 'user_ids', 'stage_id', 'date_deadline', 'priority', 'active', 'tag_ids'],
            'crm.lead': ['name', 'partner_id', 'user_id', 'stage_id', 'expected_revenue', 'probability', 'date_deadline', 'type'],
            'stock.quant': ['product_id', 'location_id', 'quantity', 'available_quantity', 'lot_id', 'package_id'],
        }
        
        return comprehensive_fields_map.get(model_name, ['name', 'active'] if model_name != 'stock.quant' else ['product_id', 'quantity'])
    
    def _get_model_metadata(self, model_name):
        """Get metadata about the model"""
        metadata_map = {
            'res.partner': {'description': 'Customers, Suppliers, and Contacts', 'primary_field': 'name'},
            'product.product': {'description': 'Products and Product Variants', 'primary_field': 'name'},
            'sale.order': {'description': 'Sales Orders and Quotations', 'primary_field': 'name'},
            'purchase.order': {'description': 'Purchase Orders', 'primary_field': 'name'},
            'account.move': {'description': 'Invoices, Bills, and Journal Entries', 'primary_field': 'name'},
            'stock.picking': {'description': 'Deliveries, Receipts, and Internal Transfers', 'primary_field': 'name'},
            'hr.employee': {'description': 'Company Employees', 'primary_field': 'name'},
            'project.project': {'description': 'Projects', 'primary_field': 'name'},
            'project.task': {'description': 'Project Tasks', 'primary_field': 'name'},
            'crm.lead': {'description': 'Leads and Opportunities', 'primary_field': 'name'},
            'stock.quant': {'description': 'Inventory Quantities', 'primary_field': 'product_id'},
        }
        
        return metadata_map.get(model_name, {'description': 'Odoo Model', 'primary_field': 'name'})
    
    def _get_common_filters(self, model_name):
        """Get common filter examples for each model"""
        filters_map = {
            'sale.order': [
                "state = 'draft' (Draft quotations)",
                "state = 'sale' (Confirmed orders)",
                "amount_total > 1000 (Orders above $1000)",
                "partner_id.name ilike 'ABC' (Orders from customer ABC)"
            ],
            'account.move': [
                "move_type = 'out_invoice' (Customer invoices)",
                "payment_state = 'not_paid' (Unpaid invoices)",
                "state = 'posted' (Posted entries)",
                "invoice_date >= '2025-01-01' (This year's invoices)"
            ],
            'res.partner': [
                "is_company = true (Companies only)",
                "is_company = True (Companies)",
                "is_company = False (Individuals)",
                "country_id.code = 'US' (US partners)"
            ],
            'product.product': [
                "list_price < 100 (Products under $100)",
                "qty_available <= 0 (Out of stock)",
                "sale_ok = true (Saleable products)",
                "categ_id.name ilike 'Electronics' (Electronics category)"
            ]
        }
        
        return filters_map.get(model_name, ["active = true (Active records)"])
    
    def _get_default_fields(self, model_name):
        """Get default fields for common models"""
        default_fields_map = {
            'res.partner': ['name', 'email', 'phone', 'is_company', 'street', 'city'],
            'product.product': ['name', 'default_code', 'list_price', 'qty_available', 'categ_id'],
            'product.template': ['name', 'list_price', 'categ_id', 'type'],
            'sale.order': ['name', 'partner_id', 'amount_total', 'state', 'date_order'],
            'purchase.order': ['name', 'partner_id', 'amount_total', 'state', 'date_order'],
            'account.move': ['name', 'partner_id', 'amount_total', 'state', 'invoice_date', 'move_type'],
            'stock.picking': ['name', 'partner_id', 'state', 'scheduled_date', 'picking_type_id'],
            'hr.employee': ['name', 'job_title', 'department_id', 'work_email', 'work_phone'],
            'project.project': ['name', 'partner_id', 'user_id', 'date_start', 'date'],
            'project.task': ['name', 'project_id', 'user_ids', 'stage_id', 'date_deadline'],
            'crm.lead': ['name', 'partner_id', 'user_id', 'stage_id', 'expected_revenue'],
            'account.payment': ['name', 'partner_id', 'amount', 'date', 'state'],
            'stock.quant': ['product_id', 'location_id', 'quantity', 'available_quantity'],
            'res.users': ['name', 'login', 'email', 'active', 'groups_id'],
        }
        
        return default_fields_map.get(model_name, ['name'])