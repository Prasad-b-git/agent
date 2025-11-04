#!/bin/bash

# Odoo Turbo AI Agent with MCP - Installation Script
# This script installs the required Python dependencies for the module

echo "🚀 Installing Odoo Turbo AI Agent with MCP dependencies..."

# Check if pip is available
if ! command -v pip &> /dev/null; then
    echo "❌ pip is not installed. Please install pip first."
    exit 1
fi

# Install Python dependencies
echo "📦 Installing Python packages..."
pip install -r python_requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ Python dependencies installed successfully!"
else
    echo "❌ Failed to install Python dependencies. Please check the error messages above."
    exit 1
fi

echo ""
echo "🎉 Installation completed successfully!"
echo ""
echo "Next steps:"
echo "1. Install the module in Odoo:"
echo "   - Go to Apps menu"  
echo "   - Update Apps List"
echo "   - Search for 'Odoo Turbo AI Agent with MCP'"
echo "   - Click Install"
echo ""
echo "2. Configure the module:"
echo "   - Go to Settings > General Settings"
echo "   - Find 'Turbo AIAgent 🚀' section"
echo "   - Add your OpenAI API key"
echo "   - Click 'Auto-Configure DB' button"
echo "   - Add database password"
echo "   - Test connections"
echo ""
echo "3. Access the chat interface:"
echo "   - Click 'Open Chat Interface' in settings"
echo "   - Or visit: http://your-odoo-url/mcp/chat"
echo ""
echo "For detailed instructions, see: INSTALLATION_GUIDE.md"