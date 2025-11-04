from odoo import fields, models, api
import os
import logging

_logger = logging.getLogger(__name__)


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    def _get_default_chatgpt_model(self):
        """Get default ChatGPT model - first available model or None"""
        try:
            # Try to find gpt-3.5-turbo first (most common)
            model = self.env['chatgpt.model'].search([('name', '=', 'gpt-3.5-turbo')], limit=1)
            if model:
                return model.id
            
            # If not found, get the first available model
            model = self.env['chatgpt.model'].search([], limit=1)
            if model:
                return model.id
                
            return False
        except:
            return False

    # OpenAI Configuration
    openapi_api_key = fields.Char(
        string="OpenAI API Key", 
        help="Your OpenAI API key for AI Agent integration", 
        config_parameter="odoo_turbo_ai_agent.openapi_api_key", 
        required=True
    )
    chatgpt_model_id = fields.Many2one(
        'chatgpt.model', 
        'AI Model', 
        ondelete='cascade', 
        default=_get_default_chatgpt_model,  
        config_parameter="odoo_turbo_ai_agent.chatgpt_model_id"
    )

    # Internal AI Agent Status (hidden from users)
    ai_agent_initialized = fields.Boolean(
        string="AI Agent Initialized", 
        help="Internal flag indicating if AI Agent backend is initialized",
        config_parameter="odoo_turbo_ai_agent.ai_agent_initialized",
        default=False
    )

    @api.model
    def get_values(self):
        """Override to set default values on first load"""
        res = super(ResConfigSettings, self).get_values()
        return res

    def action_auto_configure_database(self):
        """Action to automatically configure database settings"""
        try:
            # Auto-detect and set database configuration
            self.odoodb_host = self._get_default_db_host()
            self.odoodb_port = self._get_default_db_port()
            self.odoodb_dbname = self._get_default_db_name()
            self.odoodb_user = self._get_default_db_user()
            
            # Save the configuration
            self.set_values()
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Success',
                    'message': 'Database configuration auto-detected and saved successfully!',
                    'type': 'success',
                }
            }
        except Exception as e:
            _logger.error(f"Error auto-configuring database: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Error',
                    'message': f'Failed to auto-configure database: {str(e)}',
                    'type': 'danger',
                }
            }

    def action_test_database_connection(self):
        """Test database connection with current settings"""
        try:
            import psycopg2
            
            # Get current values
            config = {
                'host': self.odoodb_host,
                'port': int(self.odoodb_port) if self.odoodb_port else 5432,
                'dbname': self.odoodb_dbname,
                'user': self.odoodb_user,
                'password': self.odoodb_password,
            }
            
            if not config['password']:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Warning',
                        'message': 'Database password is required for testing connection.',
                        'type': 'warning',
                    }
                }
            
            # Test connection
            conn = psycopg2.connect(**config)
            conn.close()
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Success',
                    'message': 'Database connection test successful!',
                    'type': 'success',
                }
            }
            
        except ImportError:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Error',
                    'message': 'psycopg2 library not installed. Please install it: pip install psycopg2-binary',
                    'type': 'danger',
                }
            }
        except Exception as e:
            _logger.error(f"Database connection test failed: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Connection Failed',
                    'message': f'Database connection failed: {str(e)}',
                    'type': 'danger',
                }
            }

    def action_test_openai_connection(self):
        """Test OpenAI API connection"""
        try:
            if not self.openapi_api_key:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Warning',
                        'message': 'OpenAI API key is required.',
                        'type': 'warning',
                    }
                }
            
            # Test OpenAI connection
            from openai import OpenAI
            client = OpenAI(api_key=self.openapi_api_key)
            
            # Simple test call
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )
            
            # Log token usage for test call
            if hasattr(response, 'usage') and response.usage:
                _logger.info(f"OpenAI Test Call Token Usage - Prompt: {response.usage.prompt_tokens}, "
                           f"Completion: {response.usage.completion_tokens}, "
                           f"Total: {response.usage.total_tokens}, "
                           f"Model: gpt-3.5-turbo, "
                           f"Test Message: Hello")
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Success',
                    'message': 'OpenAI API connection test successful!',
                    'type': 'success',
                }
            }
            
        except ImportError:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Error',
                    'message': 'OpenAI library not installed. Please install it: pip install openai',
                    'type': 'danger',
                }
            }
        except Exception as e:
            _logger.error(f"OpenAI connection test failed: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Connection Failed',
                    'message': f'OpenAI API connection failed: {str(e)}',
                    'type': 'danger',
                }
            }

    def action_check_openai_text_models(self):
        """Fetch all text/chat models from OpenAI API and save to chatgpt.model table"""
        try:
            if not self.openapi_api_key:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Warning',
                        'message': 'OpenAI API key is required to fetch models.',
                        'type': 'warning',
                    }
                }
            
            # Get available models from OpenAI API
            from openai import OpenAI
            client = OpenAI(api_key=self.openapi_api_key)
            
            # List all models from OpenAI
            models_response = client.models.list()
            
            # Filter for text/chat models only
            valid_models = []
            
            for model in models_response.data:
                model_id = model.id
                
                # Include only text and chat models
                if any(keyword in model_id.lower() for keyword in [
                    'gpt-3.5', 'gpt-4', 'gpt-35', 'gpt-5', 'o1', 'o3',  # Chat models
                    'text-', 'davinci', 'curie', 'babbage', 'ada',  # Text completion models
                    'gpt'  # Any other GPT variants
                ]):
                    # Exclude non-text models
                    if not any(exclude in model_id.lower() for exclude in [
                        'whisper', 'dall-e', 'tts', 'embedding', 'moderation',
                        'vision', 'audio', 'image', 'speech', 'stt', 'realtime'
                    ]):
                        valid_models.append(model_id)
            
            # Sort models alphabetically for better organization
            valid_models.sort()
            
            # Save models to chatgpt.model table
            ChatGPTModel = self.env['chatgpt.model']
            
            # Get existing models to avoid duplicates
            existing_models = ChatGPTModel.search([]).mapped('name')
            
            new_models_count = 0
            updated_models = []
            
            for model_name in valid_models:
                # Check if model already exists
                if model_name not in existing_models:
                    # Create new model record
                    try:
                        new_model = ChatGPTModel.create({
                            'name': model_name
                        })
                        new_models_count += 1
                        updated_models.append(model_name)
                        _logger.info(f"Created new ChatGPT model: {model_name}")
                    except Exception as create_error:
                        _logger.warning(f"Could not create model {model_name}: {create_error}")
                else:
                    updated_models.append(model_name)
            
            # Prepare success message
            total_models = len(valid_models)
            total_in_db = len(updated_models)
            
            message_parts = [
                f"✅ Retrieved {total_models} text/chat models from OpenAI API",
                f"💾 Added {new_models_count} new models to database",
                f"📊 Total models available in dropdown: {total_in_db}",
                ""
            ]
            
            # Show some example models
            if valid_models:
                message_parts.append("🤖 Text/Chat Models Found:")
                # Show first 12 models
                for model in valid_models[:12]:
                    status = "🆕" if model in updated_models and model not in existing_models else "✅"
                    message_parts.append(f"{status} {model}")
                
                if len(valid_models) > 12:
                    message_parts.append(f"📋 ... and {len(valid_models) - 12} more models")
            
            message_parts.extend([
                "",
                "🎯 Models are now available in the 'ChatGPT Model' dropdown!",
                "🔄 You may need to refresh the page to see the updated list."
            ])
            
            # Log for debugging
            _logger.info(f"OpenAI Models Sync Complete: {total_models} total, {new_models_count} new")
            _logger.info(f"Valid models: {valid_models}")
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': f'Models Synced ({new_models_count} new)',
                    'message': '\n'.join(message_parts),
                    'type': 'success',
                    'sticky': True,
                }
            }
            
        except ImportError:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Missing Dependency',
                    'message': 'OpenAI library not installed. Please install it:\npip install openai',
                    'type': 'danger',
                    'sticky': True,
                }
            }
        except Exception as e:
            _logger.error(f"Failed to sync OpenAI models: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Sync Failed',
                    'message': f'Failed to sync OpenAI models:\n{str(e)}',
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def action_initialize_ai_agent(self):
        """Initialize AI Agent with current Odoo database context"""
        try:
            # Initialize MCP backend transparently
            self._initialize_background_mcp()
            
            # Test current database connection
            db_name = self.env.cr.dbname
            current_user = self.env.user.name
            company_name = self.env.company.name
            
            # Auto-configure using current Odoo context
            context_info = f"""
            🔧 AI Agent Initialization Complete!
            
            Database: {db_name}
            User: {current_user}
            Company: {company_name}
            
            Your AI Agent is now ready to assist with:
            • Data queries and analysis
            • Business intelligence
            • Report generation
            • System insights
            
            The AI Agent has full access to your Odoo data and is ready to help!
            """
            
            # Set initialization flag
            self.env['ir.config_parameter'].sudo().set_param(
                'odoo_turbo_ai_agent.ai_agent_initialized', 
                True
            )
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'AI Agent Initialized ✨',
                    'message': context_info,
                    'type': 'success',
                    'sticky': True,
                }
            }
            
        except Exception as e:
            _logger.error(f"Failed to initialize AI Agent: {str(e)}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Initialization Failed',
                    'message': f'Failed to initialize AI Agent:\n{str(e)}',
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def _initialize_background_mcp(self):
        """Initialize MCP backend transparently (hidden from user)"""
        try:
            # Get current Odoo database connection info
            cr = self.env.cr
            db_name = cr.dbname
            
            # Auto-configure MCP client with current connection
            mcp_client = self.env['mcp.client']
            
            # Set up background MCP without exposing to user
            mcp_client.sudo()._auto_configure_with_current_db()
            
            _logger.info(f"Background MCP initialized for database: {db_name}")
            return True
            
        except Exception as e:
            _logger.warning(f"Background MCP initialization failed: {str(e)}")
            return False

    # Remove old MCP UI fields - keep only for backend
    # mcp_license_key, mcp_default_config_id, etc. are now internal only

    @api.model
    def get_mcp_chat_url(self):
        """Get the URL for the MCP chat interface"""
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/mcp/chat"
    
    @api.model 
    def get_mcp_settings_url(self):
        """Get the URL for the MCP settings page"""
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base_url}/mcp/settings"

    def action_open_mcp_chat(self):
        """Open the MCP chat interface in a new window"""
        return {
            'type': 'ir.actions.act_url',
            'url': self.get_mcp_chat_url(),
            'target': 'new',
        }

    def action_open_mcp_settings(self):
        """Open the MCP settings page in a new window"""
        return {
            'type': 'ir.actions.act_url',
            'url': self.get_mcp_settings_url(),
            'target': 'new',
        }

    def action_open_mcp_client_config(self):
        """Open MCP Client Configuration form"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'MCP Client Configuration',
            'res_model': 'mcp.client.config',
            'view_mode': 'tree,form',
            'target': 'current',
        }

    @api.model
    def check_mcp_dependencies(self):
        """Check MCP dependencies and return status"""
        try:
            mcp_client = self.env['mcp.client']
            return mcp_client.get_dependency_status()
        except Exception as e:
            return {
                'mcp_available': False,
                'error': str(e),
                'dependencies': []
            }

    def action_check_dependencies(self):
        """Action to check and display dependency status"""
        status = self.check_mcp_dependencies()
        
        if status.get('mcp_available', False):
            message = "✅ All MCP dependencies are installed and ready!"
        else:
            missing_deps = [dep['name'] for dep in status.get('dependencies', []) if not dep.get('installed', False)]
            if missing_deps:
                message = f"❌ Missing dependencies: {', '.join(missing_deps)}\n\nPlease run: pip install -r requirements.txt"
            else:
                message = "❌ MCP dependencies not properly configured"
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': message,
                'type': 'success' if status.get('mcp_available', False) else 'danger',
                'sticky': True,
            }
        }
