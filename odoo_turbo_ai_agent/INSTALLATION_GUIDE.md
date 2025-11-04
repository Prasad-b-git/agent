# Odoo Turbo AI Agent with MCP Integration 🚀

## Overview

This enhanced Odoo module integrates OpenAI ChatGPT with Model Context Protocol (MCP) support, providing advanced AI capabilities directly within your Odoo ERP system. The module combines the original ChatGPT functionality with MCP server connectivity for enhanced context understanding and database operations.

## Features

- ✅ **OpenAI ChatGPT Integration**: Direct integration with OpenAI's API
- ✅ **MCP Server Support**: Connect to Multiple Control Protocol servers
- ✅ **Real-time Chat Interface**: Web-based chat interface with modern UI
- ✅ **Database Query Capabilities**: Direct PostgreSQL database queries through MCP
- ✅ **Auto-Configuration**: Automatic detection of database settings
- ✅ **Connection Testing**: Built-in tests for database and OpenAI connections
- ✅ **RESTful API**: JSON API endpoints for external integrations
- ✅ **Security**: Encrypted storage of sensitive credentials

## Installation

### Prerequisites

1. **Python Dependencies**: Install required Python packages:
```bash
pip install fastapi openai mcp psycopg2-binary asyncio websockets uvicorn
```

2. **Odoo Dependencies**: Ensure your Odoo instance has the `website` module installed.

### Module Installation

1. **Copy the module** to your Odoo addons directory:
```bash
cp -r odoo_turbo_ai_agent /path/to/odoo/addons/
```

2. **Update Apps List** in Odoo:
   - Go to Apps menu
   - Click "Update Apps List"

3. **Install the Module**:
   - Search for "Odoo Turbo AI Agent with MCP"
   - Click Install

## Configuration

### 1. OpenAI Configuration

1. Navigate to **Settings > General Settings**
2. Find the **"Turbo AIAgent 🚀"** section
3. Enter your **OpenAI API Key**
4. Select your preferred **ChatGPT Model**
5. Click **"Test OpenAI API"** to verify connection

### 2. Database Configuration (Auto-Detection)

The module can automatically detect your database configuration:

1. In the same settings page, click **"Auto-Configure DB"**
2. This will automatically populate:
   - Database Host
   - Database Port  
   - Database Name
   - Database User

⚠️ **Important**: You still need to manually enter the **Database Password** for security reasons.

3. After entering the password, click **"Test DB Connection"** to verify.

### 3. Manual Database Configuration

If auto-detection doesn't work, manually configure:

- **Host**: Your PostgreSQL host (usually `localhost`)
- **Port**: PostgreSQL port (usually `5432`)
- **Database Name**: Your Odoo database name
- **User**: PostgreSQL username
- **Password**: PostgreSQL password
- **Odoo User**: Your Odoo login username
- **Odoo Password**: Your Odoo login password

### 4. MCP Server Configuration

1. Go to **Settings > MCP Integration > MCP Configuration**
2. Create a new configuration or edit the default one
3. Configure your MCP servers in the "MCP Servers" tab
4. Set the MCP License Key if required

## Usage

### Chat Interface

1. **Access the Chat**: 
   - From Settings: Click "Open Chat Interface"
   - Direct URL: `/mcp/chat`

2. **Connect to MCP Server**: 
   - Select an MCP server from the dropdown
   - Click "Connect"
   - Start chatting!

### Settings Panel

1. **Access Settings**: 
   - From Settings: Click "MCP Settings Panel"
   - Direct URL: `/mcp/settings`

2. **Configure**: 
   - Manage license keys
   - View server statistics
   - Add/remove MCP servers
   - Configure database connections

### API Endpoints

The module provides RESTful API endpoints:

- `GET/POST /mcp/api/servers` - Manage MCP servers
- `POST /mcp/api/config` - Save configuration
- `POST /mcp/api/chat/process` - Process chat messages
- `POST /mcp/api/db/schema` - Get database schema
- `POST /mcp/api/db/query` - Execute database queries

## Expected Working After Installation

### What Works Automatically:
1. ✅ **Database Detection**: Host, port, database name, and user are auto-detected
2. ✅ **Odoo Integration**: Full integration with Odoo's configuration system
3. ✅ **Menu Items**: MCP menus appear in Administration section
4. ✅ **Basic Chat**: Simple chat functionality without MCP
5. ✅ **API Endpoints**: All REST endpoints are available

### What Requires Manual Configuration:
1. ⚠️ **OpenAI API Key**: Must be provided (required for AI functionality)
2. ⚠️ **Database Password**: Must be entered manually for security
3. ⚠️ **MCP License Key**: If your MCP servers require licensing
4. ⚠️ **MCP Server Paths**: Configure paths to your MCP server executables

### Configuration Steps After Installation:

1. **Immediate (Required)**:
   - Add OpenAI API Key
   - Add Database Password
   - Test connections

2. **For Full MCP Functionality**:
   - Configure MCP server paths
   - Add MCP license key (if needed)
   - Test MCP server connections

3. **Optional Enhancements**:
   - Customize chat interface
   - Configure additional database connections
   - Set up multiple MCP server configurations

## Troubleshooting

### Common Issues:

1. **"No MCP servers connected"**:
   - Check MCP server configuration
   - Verify server paths and arguments
   - Check server logs

2. **"Database connection failed"**:
   - Verify database password
   - Check PostgreSQL is running
   - Confirm database permissions

3. **"OpenAI API connection failed"**:
   - Verify API key is correct
   - Check internet connection
   - Verify API quota/billing

### Debug Mode:

Enable debug logging in Odoo configuration:
```ini
[options]
log_level = debug
log_handler = :DEBUG
```

### Support:

For technical support, contact **Techspawn Solutions** at:
- Website: https://www.techspawn.com/
- Email: support@techspawn.com

## License

This module is licensed under GPL-3. See the LICENSE file for details.

---

**Happy AI-powered ERP management! 🚀**