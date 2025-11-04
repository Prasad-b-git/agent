{
    'name': 'Odoo Turbo AI Agent with MCP 🚀',
    'version': '2.0.0',
    'license': 'GPL-3',
    'summary': 'Odoo OpenAI Chatbot Integration with AI Agent and MCP Support',
    'description': '''
        The Odoo OpenAI Chatbot Integration with AI Agent and MCP (Model Context Protocol) support 
        fuses advanced AI with the robust Odoo ERP system. Features include:
        
        * OpenAI ChatGPT integration
        * MCP server connectivity for enhanced AI capabilities
        * Real-time chat interface
        * Database query capabilities
        * Configurable AI models and servers
        * RESTful API endpoints
        * WebSocket-like functionality for real-time communication
        
        Get your Odoo ERP answers from AI with enhanced context understanding through MCP.
        
        📋 POST-INSTALLATION STEPS:
        1. Install Python dependencies: pip install -r requirements.txt
        2. Go to Settings → Turbo AIAgent 🚀
        3. Click "Check Dependencies" to verify installation
        4. Configure your OpenAI API key and MCP settings
        
        Web interfaces: /mcp/chat and /mcp/settings
    ''',
    'author': 'Techspawn Solutions',
    'company': 'Techspawn Solutions',
    'website': "https://www.techspawn.com/",
    'category': 'Extra Tools',
    'depends': ['base', 'base_setup', 'mail', 'website'],
    'data': [
        'security/ir.model.access.csv',
        'views/mcp_views.xml',
        'views/res_config_settings_views.xml',
        'data/chatgpt_model_data.xml',
        'data/mail_channel_data.xml',
        'data/user_partner_data.xml',
        'data/mcp_data.xml',
        'templates/chat.xml',
        'templates/settings.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'odoo_turbo_ai_agent/static/css/chat.css',
            'odoo_turbo_ai_agent/static/js/chat.js',
            'odoo_turbo_ai_agent/static/js/settings.js',
        ],
        'website.assets_frontend': [
            'odoo_turbo_ai_agent/static/css/chat.css',
            'odoo_turbo_ai_agent/static/js/chat.js',
            'odoo_turbo_ai_agent/static/js/settings.js',
        ],
    },
    'external_dependencies': {
        'python': []
    },
    'images': ['static/description/banner.gif'],
    'installable': True,
    'application': True,
    'auto_install': False,
}
