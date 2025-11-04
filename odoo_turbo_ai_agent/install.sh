#!/bin/bash

# Odoo Turbo AI Agent with MCP Integration - Installation Script
echo "🚀 Installing Odoo Turbo AI Agent with MCP Integration..."

# Check if we're in the right directory
if [ ! -f "__manifest__.py" ]; then
    echo "❌ Error: Please run this script from the module directory"
    exit 1
fi

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
required_version="3.8"

if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
    echo "❌ Error: Python 3.8 or higher is required"
    echo "Current version: $(python3 --version)"
    exit 1
fi

echo "✅ Python version check passed"

# Install Python dependencies
echo "📦 Installing Python dependencies..."
if command -v pip3 &> /dev/null; then
    pip3 install -r requirements.txt
elif command -v pip &> /dev/null; then
    pip install -r requirements.txt
else
    echo "❌ Error: pip is not installed"
    exit 1
fi

if [ $? -eq 0 ]; then
    echo "✅ Dependencies installed successfully"
else
    echo "❌ Error installing dependencies"
    exit 1
fi

# Check if Odoo is running
if pgrep -f "odoo" > /dev/null; then
    echo "⚠️  Warning: Odoo is currently running"
    echo "Please restart Odoo after installation to load the new module"
else
    echo "ℹ️  Odoo is not currently running"
fi

# Create symbolic link if module is not in addons path
if [ ! -L "/opt/odoo/addons/odoo_turbo_ai_agent" ] && [ -d "/opt/odoo/addons" ]; then
    echo "🔗 Creating symbolic link in /opt/odoo/addons/"
    sudo ln -sf "$(pwd)" "/opt/odoo/addons/odoo_turbo_ai_agent"
fi

echo ""
echo "🎉 Installation completed!"
echo ""
echo "Next steps:"
echo "1. Restart your Odoo server"
echo "2. Update the app list in Odoo"
echo "3. Install the 'Odoo Turbo AI Agent with MCP' module"
echo "4. Configure your API keys in Settings → Turbo AIAgent 🚀"
echo ""
echo "Web interfaces will be available at:"
echo "- Chat: http://your-odoo-server/mcp/chat"  
echo "- Settings: http://your-odoo-server/mcp/settings"
echo ""
echo "For more information, see README.md"