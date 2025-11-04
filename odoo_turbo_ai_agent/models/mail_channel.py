from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
from markupsafe import Markup
import logging

_logger = logging.getLogger(__name__)


class CommunicationChannel(models.Model):
    _inherit = 'discuss.channel'

    def _notify_thread(self, message, msg_vals=False, **kwargs):
        rdata = super(CommunicationChannel, self)._notify_thread(message, msg_vals=msg_vals, **kwargs)
        chatgpt_channel_id = self.env.ref('odoo_turbo_ai_agent.channel_chatgpt')
        user_chatgpt = self.env.ref("odoo_turbo_ai_agent.user_chatgpt")
        partner_chatgpt = self.env.ref("odoo_turbo_ai_agent.partner_chatgpt")
        author_id = msg_vals.get('author_id')
        chatgpt_name = str(partner_chatgpt.name or '') + ', '
        prompt = msg_vals.get('body')

        if not prompt:
            return rdata
        try:
            if author_id != partner_chatgpt.id and (chatgpt_name in msg_vals.get('record_name', '') or 'ChatGPT,' in msg_vals.get('record_name', '')) and self.channel_type == 'chat':
                res = self._get_chatgpt_response(prompt=prompt)
                self.with_user(user_chatgpt).message_post(body=res, message_type='comment', subtype_xmlid='mail.mt_comment')
            elif author_id != partner_chatgpt.id and msg_vals.get('model', '') == 'discuss.channel' and msg_vals.get('res_id', 0) == chatgpt_channel_id.id:
                res = self._get_chatgpt_response(prompt=prompt)
                chatgpt_channel_id.with_user(user_chatgpt).message_post(body=res, message_type='comment', subtype_xmlid='mail.mt_comment')

        except Exception as e:
            # Log or handle exceptions more specifically
            _logger.error("Error in ChatGPT response: %s", e)
            pass

        return rdata

    def _get_chatgpt_response(self, prompt):
        """AI Agent response with transparent MCP backend integration"""
        ICP = self.env['ir.config_parameter'].sudo()
        
        try:
            # Get OpenAI API key
            api_key = ICP.get_param('odoo_turbo_ai_agent.openapi_api_key')
            if not api_key:
                return "🔑 OpenAI API key not configured. Please set it in Settings → AI Agent Configuration"
            
            # Get model name
            gpt_model_id = ICP.get_param('odoo_turbo_ai_agent.chatgpt_model_id')
            gpt_model = 'gpt-3.5-turbo'  # default
            if gpt_model_id:
                try:
                    model_rec = self.env['chatgpt.model'].browse(int(gpt_model_id))
                    if model_rec.exists():
                        gpt_model = model_rec.name
                except (ValueError, TypeError):
                    _logger.warning("Invalid AI model ID, using default")
            
            # AI-First Approach: Let AI analyze every message and decide what to do
            try:
                import openai
                openai_client = openai.OpenAI(api_key=api_key)
                
                # Generate dynamic context based on current Odoo instance
                context_data = self._generate_comprehensive_context()
                
                # Phase 1: AI Analysis and Query Planning
                system_content = f"""You are an AI Agent for this Odoo ERP system. Provide short, accurate responses with real data.

**Your Task:**
1. Understand what the user wants
2. If you need Odoo data, respond: "QUERY_NEEDED: [what data]"
3. If no data needed, give a brief, helpful answer

**Available Data:**
- Contacts/Partners
- Products 
- Sales Orders
- Invoices
- Users/Employees
- Any Odoo records

**Response Style:**
- SHORT and direct
- Show actual data when available
- Use simple formatting
- No lengthy analysis

User request: "{str(prompt)}" """
                
                # Get AI's initial analysis
                response = openai_client.chat.completions.create(
                    model=gpt_model,
                    messages=[
                        {"role": "system", "content": system_content},
                        {"role": "user", "content": str(prompt)}
                    ],
                    max_completion_tokens=1500
                )
                
                ai_response = response.choices[0].message.content
                
                # Log token usage for Phase 1
                if hasattr(response, 'usage') and response.usage:
                    _logger.info(f"OpenAI Phase 1 Token Usage - Prompt: {response.usage.prompt_tokens}, "
                               f"Completion: {response.usage.completion_tokens}, "
                               f"Total: {response.usage.total_tokens}, "
                               f"Model: {gpt_model}")
                
                # Phase 2: Check if AI needs additional data
                if "QUERY_NEEDED:" in ai_response:
                    # AI has determined it needs specific data
                    # First try MCP processing for the specific data request
                    mcp_result = self._process_with_background_mcp(prompt)
                    
                    # If MCP doesn't have what we need, try direct query processing
                    if not mcp_result:
                        mcp_result = self._execute_query_from_prompt(prompt)
                    
                    # Phase 3: AI formats final response with retrieved data
                    if mcp_result:
                        final_system_content = f"""Format this Odoo data into a clean, short response.

**Data Retrieved:**
{mcp_result}

**User Asked:** {str(prompt)}

**Format Guidelines:**
- Show the actual data clearly
- Keep it short and direct
- Use simple bullet points or tables
- No lengthy analysis
- Just the facts the user requested
"""
                        
                        final_response = openai_client.chat.completions.create(
                            model=gpt_model,
                            messages=[
                                {"role": "system", "content": final_system_content},
                                {"role": "user", "content": f"Show the data clearly and concisely"}
                            ],
                            max_completion_tokens=800  # Reduced for shorter responses
                        )
                        
                        # Log token usage for Phase 3
                        if hasattr(final_response, 'usage') and final_response.usage:
                            _logger.info(f"OpenAI Phase 3 Token Usage - Prompt: {final_response.usage.prompt_tokens}, "
                                       f"Completion: {final_response.usage.completion_tokens}, "
                                       f"Total: {final_response.usage.total_tokens}, "
                                       f"Model: {gpt_model}")
                        
                        return Markup(final_response.choices[0].message.content)
                    else:
                        # If we couldn't get the data, give a short response
                        return Markup("I need access to that data from your Odoo system. Please check if the information exists in your database.")
                else:
                    # AI can respond directly without additional data
                    return Markup(ai_response)
                
            except ImportError:
                return "OpenAI library not installed. Please install it: pip install openai"
            except Exception as openai_error:
                _logger.error("OpenAI API error: %s", openai_error)
                # Provide more specific error messages
                if "401" in str(openai_error):
                    return "Invalid OpenAI API key. Please check your API key in Settings → Turbo AIAgent 🚀"
                elif "insufficient_quota" in str(openai_error):
                    return "OpenAI API quota exceeded. Please check your OpenAI account billing."
                elif "rate_limit" in str(openai_error):
                    return "OpenAI API rate limit exceeded. Please try again in a moment."
                else:
                    return f"OpenAI API error: {str(openai_error)}"
                
        except Exception as e:
            _logger.error("Error in AI Agent response: %s", e)
            return "🔧 Something went wrong with the AI response. Please check the logs for details."
    
    def _process_with_background_mcp(self, prompt):
        """Process prompt using background MCP (transparent to user)"""
        try:
            # Get background MCP configuration
            ICP = self.env['ir.config_parameter'].sudo()
            config_id = ICP.get_param('odoo_turbo_ai_agent.background_mcp_config_id')
            
            if not config_id:
                # Auto-initialize if not configured
                mcp_client = self.env['mcp.client']
                config = mcp_client.sudo()._auto_configure_with_current_db()
                if config:
                    config_id = config.id
                else:
                    return None
            
            # Process through MCP client transparently
            mcp_client = self.env['mcp.client']
            result = mcp_client.sudo().process_message_directly(prompt, int(config_id))
            
            if result and result != "No specific information found.":
                return f"🤖 **AI Agent Analysis**\n\n{result}"
            
            return None
            
        except Exception as e:
            _logger.warning(f"Background MCP processing failed: {str(e)}")
            return None
    
    def _get_odoo_context_for_ai(self, prompt):
        """Execute queries and provide direct answers based on user prompt"""
        try:
            # First, try to execute the query directly and return the result
            direct_result = self._execute_query_from_prompt(prompt)
            if direct_result:
                return f"""You are an advanced AI assistant integrated with Odoo ERP. 

QUERY RESULT: {direct_result}

Provide this result directly to the user in a clear, conversational format. No need for additional context or explanations unless specifically asked."""
            
            # Fallback to basic system prompt
            return """You are an advanced AI assistant integrated with Odoo ERP system. You can execute queries and provide specific data from this Odoo instance.
            
Available capabilities:
- Query any Odoo model (res.partner, sale.order, product.template, etc.)
- Count records, get lists, filter data
- Access company information
- Retrieve user statistics

Execute queries directly based on user requests and provide specific results."""
            
        except Exception as e:
            _logger.error("Error generating Odoo context: %s", e)
            return "You are an advanced AI assistant integrated with Odoo ERP system."
    
    def _execute_query_from_prompt(self, prompt):
        """Advanced natural language processing and query execution engine"""
        try:
            prompt_lower = prompt.lower().strip()
            
            # Advanced intent detection using multiple patterns
            intent = self._detect_user_intent(prompt_lower)
            
            if intent:
                return self._execute_intelligent_query(intent, prompt_lower)
            
            return None
            
        except Exception as e:
            _logger.error("Error executing query from prompt: %s", e)
            return None
    
    def _detect_user_intent(self, prompt_lower):
        """Advanced intent detection with contextual understanding"""
        
        # Define sophisticated intent patterns
        intent_patterns = {
            'user_count': [
                ['total', 'user'], ['how', 'many', 'user'], ['number', 'user'], 
                ['count', 'user'], ['user', 'statistics'], ['all', 'user']
            ],
            'user_list': [
                ['list', 'user'], ['show', 'user'], ['all', 'user', 'name'], 
                ['get', 'user'], ['display', 'user'], ['users', 'in', 'system']
            ],
            'partner_count': [
                ['total', 'contact'], ['how', 'many', 'partner'], ['number', 'contact'],
                ['count', 'partner'], ['total', 'partner'], ['contact', 'statistics']
            ],
            'partner_list': [
                ['list', 'contact'], ['show', 'partner'], ['all', 'contact'],
                ['get', 'partner'], ['contacts', 'in'], ['partner', 'model'],
                ['res.partner', 'model'], ['display', 'contact']
            ],
            'customer_analysis': [
                ['customer', 'count'], ['how', 'many', 'customer'], ['total', 'customer'],
                ['customer', 'statistics'], ['client', 'count']
            ],
            'sales_analysis': [
                ['sales', 'order'], ['total', 'revenue'], ['income'], ['earnings'],
                ['sales', 'statistics'], ['order', 'count'], ['revenue', 'report']
            ],
            'specific_order': [
                ['order', 'number'], ['sales', 'order', 'so'], ['quotation'], ['s00'],
                ['order', 'details'], ['show', 'order'], ['get', 'order']
            ],
            'product_analysis': [
                ['product', 'count'], ['product', 'statistics'], ['how', 'many', 'product']
            ],
            'product_list': [   
                ['product', 'list'], ['list', 'product'], ['show', 'product'], ['all', 'product'],
                ['give', 'me', 'product'], ['products'], ['inventory', 'list'], ['catalog', 'list'],
                ['full', 'list'], ['list', 'of', 'products'], ['product', 'names'], ['product', 'details']
            ],
            'company_info': [
                ['company', 'name'], ['company', 'info'], ['database', 'info'],
                ['system', 'info'], ['organization'], ['business', 'details']
            ]
        }
        
        # Check for pattern matches
        for intent, patterns in intent_patterns.items():
            for pattern in patterns:
                if all(word in prompt_lower for word in pattern):
                    return intent
        
        # Check for specific order numbers or references
        import re
        order_pattern = r'(?:order|quotation|s0+\d+|\bso\d+|sales.*order.*\d+)'
        if re.search(order_pattern, prompt_lower):
            return 'specific_order'
        
        # Fallback pattern matching for common phrases
        if any(phrase in prompt_lower for phrase in ['tell me', 'show me', 'give me', 'i want', 'can you']):
            if any(word in prompt_lower for word in ['user', 'users']):
                return 'user_list' if any(w in prompt_lower for w in ['list', 'all', 'show']) else 'user_count'
            elif any(word in prompt_lower for word in ['contact', 'partner', 'res.partner']):
                return 'partner_list' if any(w in prompt_lower for w in ['list', 'all', 'show']) else 'partner_count'
            elif any(word in prompt_lower for word in ['customer', 'client']):
                return 'customer_analysis'
            elif any(word in prompt_lower for word in ['sales', 'order', 'revenue']):
                return 'sales_analysis'
            elif any(word in prompt_lower for word in ['product', 'item', 'inventory']):
                if any(w in prompt_lower for w in ['list', 'all', 'show', 'give me', 'names', 'full']):
                    return 'product_list'
                else:
                    return 'product_analysis'
        
        return None
    
    def _execute_intelligent_query(self, intent, prompt_lower):
        """Execute sophisticated queries with professional formatting"""
        
        try:
            if intent == 'user_count':
                return self._get_user_statistics()
            
            elif intent == 'user_list':
                return self._get_user_directory()
            
            elif intent == 'partner_count':
                return self._get_partner_statistics()
            
            elif intent == 'partner_list':
                return self._get_partner_directory()
            
            elif intent == 'customer_analysis':
                return self._get_customer_analysis()
            
            elif intent == 'sales_analysis':
                return self._get_sales_intelligence()
            
            elif intent == 'product_analysis':
                return self._get_product_analytics()
            
            elif intent == 'product_list':
                return self._get_product_directory()
            
            elif intent == 'company_info':
                return self._get_company_overview()
            
            elif intent == 'specific_order':
                return self._get_specific_order_details(prompt_lower)
                
        except Exception as e:
            _logger.error(f"Error executing intelligent query for intent '{intent}': {e}")
            return f"I encountered an issue while retrieving {intent.replace('_', ' ')} data. Please try again."
        
        return None
    
    def _get_user_statistics(self):
        """Professional user statistics analysis"""
        total_users = self.env['res.users'].search_count([])
        active_users = self.env['res.users'].search_count([('active', '=', True)])
        internal_users = self.env['res.users'].search_count([('share', '=', False), ('active', '=', True)])
        portal_users = self.env['res.users'].search_count([('share', '=', True), ('active', '=', True)])
        inactive_users = total_users - active_users
        
        return f"""📊 **User Analytics Summary**

🔢 **Total Users:** {total_users}
✅ **Active Users:** {active_users}
👥 **Internal Users:** {internal_users}
🌐 **Portal Users:** {portal_users}
⚫ **Inactive Users:** {inactive_users}

📈 **Activity Rate:** {(active_users/total_users*100):.1f}% active users"""
    
    def _get_user_directory(self):
        """Professional user directory with role analysis"""
        users = self.env['res.users'].search([('active', '=', True)], order='name', limit=25)
        
        if not users:
            return "No active users found in the system."
        
        directory = ["👥 **Active User Directory**\n"]
        
        for i, user in enumerate(users, 1):
            role = "🔧 Internal" if not user.share else "🌐 Portal"
            login_info = f" • Login: {user.login}" if user.login != user.name.lower().replace(' ', '') else ""
            directory.append(f"{i:2d}. **{user.name}** ({role}){login_info}")
        
        if len(users) == 25:
            total_active = self.env['res.users'].search_count([('active', '=', True)])
            directory.append(f"\n📋 Showing first 25 of {total_active} active users")
        
        return "\n".join(directory)
    
    def _get_partner_statistics(self):
        """Comprehensive partner/contact analysis"""
        total_partners = self.env['res.partner'].search_count([])
        active_partners = self.env['res.partner'].search_count([('active', '=', True)])
        companies = self.env['res.partner'].search_count([('is_company', '=', True), ('active', '=', True)])
        individuals = self.env['res.partner'].search_count([('is_company', '=', False), ('active', '=', True)])
        # Use category_id or partner_type instead of customer_rank/supplier_rank which don't exist in Odoo 18
        customers = self.env['res.partner'].search_count([('is_company', '=', True), ('active', '=', True)])
        suppliers = self.env['res.partner'].search_count([('supplier_invoice_count', '>', 0)]) if self.env['res.partner']._fields.get('supplier_invoice_count') else 0
        
        return f"""📋 **Contact & Partner Analytics**

🔢 **Total Contacts:** {total_partners}
✅ **Active Contacts:** {active_partners}
🏢 **Companies:** {companies}
👤 **Individuals:** {individuals}
🛒 **Customers:** {customers}
📦 **Suppliers:** {suppliers}

📊 **Distribution:** {(companies/active_partners*100):.1f}% companies, {(individuals/active_partners*100):.1f}% individuals"""
    
    def _get_partner_directory(self):
        """Professional contact directory with business intelligence"""
        partners = self.env['res.partner'].search([('active', '=', True)], order='name', limit=20)
        
        if not partners:
            return "No active contacts found in the system."
        
        directory = ["📇 **Contact Directory** (res.partner model)\n"]
        
        for i, partner in enumerate(partners, 1):
            # Determine contact type and role
            contact_type = "🏢" if partner.is_company else "👤"
            roles = []
            # Use available fields instead of customer_rank/supplier_rank
            if partner.is_company: roles.append("Company")
            if hasattr(partner, 'supplier_invoice_count') and partner.supplier_invoice_count > 0: roles.append("Supplier")
            role_text = f" • {'/'.join(roles)}" if roles else ""
            
            email_text = f" • {partner.email}" if partner.email else ""
            directory.append(f"{i:2d}. {contact_type} **{partner.name}**{email_text}{role_text}")
        
        total_count = self.env['res.partner'].search_count([('active', '=', True)])
        if total_count > 20:
            directory.append(f"\n📊 Displaying first 20 of {total_count} total contacts")
        
        return "\n".join(directory)
    
    def _get_customer_analysis(self):
        """Advanced customer intelligence"""
        customers = self.env['res.partner'].search_count([('is_company', '=', True), ('active', '=', True)])
        customer_companies = self.env['res.partner'].search_count([('is_company', '=', True), ('active', '=', True)])
        customer_individuals = self.env['res.partner'].search_count([('is_company', '=', False), ('active', '=', True)])
        
        # Get recent customers (created in last 30 days)
        from datetime import datetime, timedelta
        recent_date = datetime.now() - timedelta(days=30)
        recent_customers = self.env['res.partner'].search_count([
            ('is_company', '=', True),
            ('create_date', '>=', recent_date)
        ])
        
        return f"""🛒 **Customer Intelligence Report**

👥 **Total Customers:** {customers}
🏢 **Corporate Customers:** {customer_companies}
👤 **Individual Customers:** {customer_individuals}
🆕 **New Customers (30 days):** {recent_customers}

📈 **Customer Mix:** {(customer_companies/customers*100):.1f}% corporate, {(customer_individuals/customers*100):.1f}% individual"""
    
    def _get_sales_intelligence(self):
        """Comprehensive sales analytics"""
        total_orders = self.env['sale.order'].search_count([])
        confirmed_orders = self.env['sale.order'].search_count([('state', 'in', ['sale', 'done'])])
        draft_orders = self.env['sale.order'].search_count([('state', '=', 'draft')])
        
        # Calculate revenue
        confirmed_order_records = self.env['sale.order'].search([('state', 'in', ['sale', 'done'])])
        total_revenue = sum(order.amount_total for order in confirmed_order_records)
        currency = self.env.company.currency_id.symbol or "$"
        
        # Average order value
        avg_order = total_revenue / confirmed_orders if confirmed_orders > 0 else 0
        
        return f"""💰 **Sales Performance Dashboard**

📊 **Order Statistics:**
• Total Orders: {total_orders}
• Confirmed Orders: {confirmed_orders}
• Draft Orders: {draft_orders}

💵 **Revenue Analytics:**
• Total Revenue: {currency}{total_revenue:,.2f}
• Average Order Value: {currency}{avg_order:,.2f}
• Conversion Rate: {(confirmed_orders/total_orders*100):.1f}%"""
    
    def _get_product_analytics(self):
        """Product catalog intelligence"""
        total_products = self.env['product.template'].search_count([])
        active_products = self.env['product.template'].search_count([('active', '=', True)])
        saleable_products = self.env['product.template'].search_count([('sale_ok', '=', True)])
        purchaseable_products = self.env['product.template'].search_count([('purchase_ok', '=', True)])
        
        return f"""📦 **Product Catalog Analytics**

📊 **Inventory Overview:**
• Total Products: {total_products}
• Active Products: {active_products}
• Saleable Products: {saleable_products}
• Purchaseable Products: {purchaseable_products}

📈 **Catalog Health:** {(active_products/total_products*100):.1f}% active products"""
    
    def _get_product_directory(self):
        """Complete product list with details"""
        products = self.env['product.template'].search([('active', '=', True)], order='name', limit=50)
        
        if not products:
            return "No active products found in the system."
        
        directory = ["📦 **Product Directory**\n"]
        
        for i, product in enumerate(products, 1):
            # Get basic product info
            price = product.list_price or 0
            currency = self.env.company.currency_id.symbol
            
            # Sales/Purchase status
            status = []
            if product.sale_ok:
                status.append("🛒 Sale")
            if product.purchase_ok:
                status.append("📥 Purchase")
            
            status_text = " • " + " | ".join(status) if status else ""
            price_text = f" • {currency}{price:.2f}" if price > 0 else ""
            
            directory.append(f"{i:2d}. **{product.name}**{price_text}{status_text}")
        
        total_products = self.env['product.template'].search_count([('active', '=', True)])
        if len(products) == 50 and total_products > 50:
            directory.append(f"\n📋 Showing first 50 of {total_products} active products")
        else:
            directory.append(f"\n📋 Total: {total_products} active products")
        
        return "\n".join(directory)
    
    def _get_company_overview(self):
        """Professional company information"""
        company = self.env.company
        user_count = self.env['res.users'].search_count([('active', '=', True)])
        
        return f"""🏢 **Organization Overview**

**Company:** {company.name}
**Database:** {self.env.cr.dbname}
**Currency:** {company.currency_id.name} ({company.currency_id.symbol})
**Active Users:** {user_count}
**System:** Odoo 18 Enterprise"""
    
    def _get_specific_order_details(self, prompt_lower):
        """Get detailed information about a specific sales order"""
        import re
        
        # Extract order number from the prompt
        order_number = None
        
        # Look for patterns like S00016, SO16, etc.
        patterns = [
            r's0*(\d+)',  # S00016, S016, S16
            r'so(\d+)',   # SO16
            r'order\s*(?:number\s*)?(\d+)',  # order 16, order number 16
            r'quotation\s*(\d+)',  # quotation 16
            r'\b(\d+)\b'  # any standalone number
        ]
        
        for pattern in patterns:
            match = re.search(pattern, prompt_lower)
            if match:
                order_number = match.group(1)
                break
        
        if not order_number:
            return "Please specify the order number (e.g., 'Show me order S00016' or 'Details of order 16')"
        
        try:
            # Search for the order by name (like S00016)
            order_name = f"S{order_number.zfill(5)}"  # Convert 16 to S00016
            order = self.env['sale.order'].search([('name', '=', order_name)], limit=1)
            
            if not order:
                # Try searching with different formats
                alternative_names = [f"S{order_number}", f"SO{order_number}", order_number]
                for alt_name in alternative_names:
                    order = self.env['sale.order'].search([('name', 'ilike', alt_name)], limit=1)
                    if order:
                        break
            
            if not order:
                return f"❌ Sales order '{order_number}' not found. Please check the order number and try again."
            
            # Format order details professionally
            currency = order.currency_id.symbol or '$'
            
            # Get order lines details
            order_lines = []
            for line in order.order_line:
                line_info = f"• **{line.product_id.name}** - Qty: {line.product_uom_qty:.0f} @ {currency}{line.price_unit:.2f} = {currency}{line.price_subtotal:.2f}"
                order_lines.append(line_info)
            
            # Determine order status with emoji
            state_emoji = {
                'draft': '📝',
                'sent': '📧', 
                'sale': '✅',
                'done': '🏆',
                'cancel': '❌'
            }
            
            status_emoji = state_emoji.get(order.state, '📋')
            
            return f"""📋 **Sales Order {order.name} Details**

**Customer:** 🏢 {order.partner_id.name}
**Order Date:** 📅 {order.date_order.strftime('%B %d, %Y at %I:%M %p')}
**Status:** {status_emoji} {order.state.title()}
**Salesperson:** 👤 {order.user_id.name if order.user_id else 'Not assigned'}

**📦 Products Ordered:**
{chr(10).join(order_lines)}

**💰 Financial Summary:**
• Subtotal: {currency}{order.amount_untaxed:,.2f}
• Taxes: {currency}{(order.amount_total - order.amount_untaxed):,.2f}
• **Total Amount: {currency}{order.amount_total:,.2f}**

**📍 Delivery Information:**
• Address: {order.partner_shipping_id.name if order.partner_shipping_id else order.partner_id.name}
• Payment Terms: {order.payment_term_id.name if order.payment_term_id else 'Immediate'}

**📊 Order Progress:**
• Created: {order.create_date.strftime('%m/%d/%Y')}
• Updated: {order.write_date.strftime('%m/%d/%Y')}"""
            
        except Exception as e:
            _logger.error(f"Error fetching order details: {e}")
            return f"❌ Error retrieving order details for '{order_number}'. Please verify the order exists and try again."
    
    def _generate_comprehensive_context(self):
        """Generate comprehensive system context for AI"""
        try:
            context_parts = []
            
            # Company Overview
            company = self.env.company
            context_parts.append(f"Company: {company.name} | Database: {self.env.cr.dbname} | Currency: {company.currency_id.name}")
            
            # User Statistics
            total_users = self.env['res.users'].search_count([])
            active_users = self.env['res.users'].search_count([('active', '=', True)])
            context_parts.append(f"Users: {active_users} active / {total_users} total")
            
            # Partner Statistics  
            total_partners = self.env['res.partner'].search_count([('active', '=', True)])
            customers = self.env['res.partner'].search_count([('is_company', '=', True), ('active', '=', True)])
            context_parts.append(f"Contacts: {total_partners} total, {customers} customers")
            
            # Sales Overview
            try:
                total_orders = self.env['sale.order'].search_count([])
                confirmed_orders = self.env['sale.order'].search_count([('state', 'in', ['sale', 'done'])])
                if total_orders > 0:
                    context_parts.append(f"Sales: {confirmed_orders} confirmed / {total_orders} total orders")
            except:
                pass  # Sales module might not be installed
            
            # Product Overview  
            try:
                products = self.env['product.template'].search_count([('active', '=', True)])
                if products > 0:
                    context_parts.append(f"Products: {products} active items")
            except:
                pass  # Product module might not be installed
                
            return " | ".join(context_parts)
            
        except Exception as e:
            _logger.error(f"Error generating comprehensive context: {e}")
            return f"Odoo System: {self.env.cr.dbname}"
    
    def _execute_safe_query(self, query_type, additional_context=""):
        """Execute safe, predefined queries based on user requests"""
        try:
            if query_type == 'user_count':
                return self.env['res.users'].search_count([])
            elif query_type == 'active_user_count':
                return self.env['res.users'].search_count([('active', '=', True)])
            elif query_type == 'customer_count':
                return self.env['res.partner'].search_count([('is_company', '=', True), ('active', '=', True)])
            elif query_type == 'partner_count':
                return self.env['res.partner'].search_count([])
            elif query_type == 'product_count':
                return self.env['product.template'].search_count([])
            elif query_type == 'sales_order_count':
                return self.env['sale.order'].search_count([])
            elif query_type == 'company_name':
                return self.env.company.name
            elif query_type == 'database_name':
                return self.env.cr.dbname
            else:
                return None
        except Exception as e:
            _logger.error(f"Error executing query {query_type}: {e}")
            return None
