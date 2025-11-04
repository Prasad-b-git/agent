#!/usr/bin/env python3
"""
Script to automatically generate chatgpt_model_data.xml with OpenAI text/chat models.
This script fetches models from OpenAI API and creates the XML data file.
"""

import os
import sys
from datetime import datetime

def get_openai_models(api_key):
    """Fetch text/chat models from OpenAI API"""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        
        # List all models
        models_response = client.models.list()
        
        # Filter for text/chat models only
        valid_models = []
        
        for model in models_response.data:
            model_id = model.id
            
            # Only include text and chat models
            if any(keyword in model_id.lower() for keyword in [
                'gpt-3.5', 'gpt-4', 'gpt-35', 'gpt-5',  # Chat models
                'text-', 'davinci', 'curie', 'babbage', 'ada',  # Text completion models
                'gpt'  # Any other GPT variants
            ]):
                # Exclude non-text models
                if not any(exclude in model_id.lower() for exclude in [
                    'whisper', 'dall-e', 'tts', 'embedding', 'moderation',
                    'vision', 'audio', 'image', 'speech', 'stt', 'realtime'
                ]):
                    valid_models.append({
                        'id': model_id,
                        'created': model.created,
                    })
        
        # Sort by creation date (newest first)
        valid_models.sort(key=lambda x: x['created'], reverse=True)
        
        return [model['id'] for model in valid_models]
        
    except ImportError:
        print("❌ OpenAI library not installed. Please run: pip install openai")
        return None
    except Exception as e:
        print(f"❌ Error fetching models: {e}")
        return None

def create_xml_id(model_name):
    """Create a valid XML ID from model name"""
    # Replace special characters with underscores
    xml_id = model_name.replace('-', '_').replace('.', '_').replace(':', '_')
    # Remove any other special characters
    xml_id = ''.join(c if c.isalnum() or c == '_' else '_' for c in xml_id)
    # Ensure it starts with a letter
    if xml_id and xml_id[0].isdigit():
        xml_id = 'model_' + xml_id
    return f"chatgpt_model_{xml_id}"

def get_model_description(model_name):
    """Get a description for known models"""
    descriptions = {
        'gpt-4o': "OpenAI's GPT-4o model - advanced multimodal capabilities",
        'gpt-4o-mini': "OpenAI's GPT-4o Mini model - cost-effective multimodal",
        'gpt-4-turbo': "OpenAI's GPT-4 Turbo model - faster and more efficient GPT-4",
        'gpt-4': "OpenAI's GPT-4 model - high-quality text generation and reasoning",
        'gpt-3.5-turbo': "OpenAI's GPT-3.5 Turbo model - fast and efficient for most tasks",
        'gpt-3.5-turbo-16k': "OpenAI's GPT-3.5 Turbo 16K model - extended context length",
        'gpt-3.5-turbo-instruct': "OpenAI's GPT-3.5 Turbo Instruct model - instruction following",
        'text-davinci-003': "OpenAI's text-davinci-003 - high-quality text completion",
        'text-davinci-002': "OpenAI's text-davinci-002 - text completion model",
        'text-curie-001': "OpenAI's text-curie-001 - balanced performance text model",
        'text-babbage-001': "OpenAI's text-babbage-001 - capable and fast text model",
        'text-ada-001': "OpenAI's text-ada-001 - simple text completion tasks",
        'o1-preview': "OpenAI's o1-preview - advanced reasoning model",
        'o1-mini': "OpenAI's o1-mini - compact reasoning model",
        'o3-mini': "OpenAI's o3-mini model - reasoning focused",
        'gpt-5-pro': "OpenAI's GPT-5 Pro model - next generation AI",
    }
    
    # Check for exact match first
    if model_name in descriptions:
        return descriptions[model_name]
    
    # Check for partial matches
    for key, desc in descriptions.items():
        if key in model_name:
            return desc
    
    # Generate generic description based on model name
    if 'gpt-5' in model_name:
        return f"OpenAI's {model_name} - next generation AI model"
    elif 'gpt-4' in model_name:
        return f"OpenAI's {model_name} - advanced language model"
    elif 'gpt-3.5' in model_name:
        return f"OpenAI's {model_name} - efficient language model"
    elif 'text-' in model_name:
        return f"OpenAI's {model_name} - text completion model"
    elif 'gpt' in model_name:
        return f"OpenAI's {model_name} - language model"
    else:
        return f"OpenAI's {model_name} model"

def generate_xml_data(models):
    """Generate XML data content"""
    xml_content = []
    xml_content.append('<?xml version="1.0" encoding="utf-8"?>')
    xml_content.append('<odoo>')
    xml_content.append('    <data noupdate="1">')
    xml_content.append('        <!-- Auto-generated ChatGPT models from OpenAI API -->')
    xml_content.append(f'        <!-- Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} -->')
    xml_content.append(f'        <!-- Total models: {len(models)} -->')
    xml_content.append('')
    
    for model_name in models:
        xml_id = create_xml_id(model_name)
        description = get_model_description(model_name)
        
        xml_content.append(f'        <record id="{xml_id}" model="chatgpt.model">')
        xml_content.append(f'            <field name="name">{model_name}</field>')
        xml_content.append(f'            <field name="active">True</field>')
        xml_content.append(f'            <field name="description">{description}</field>')
        xml_content.append('        </record>')
    
    xml_content.append('    </data>')
    xml_content.append('</odoo>')
    
    return '\n'.join(xml_content)

def backup_existing_file(file_path):
    """Backup existing file"""
    if os.path.exists(file_path):
        backup_path = f"{file_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        import shutil
        shutil.copy2(file_path, backup_path)
        print(f"📄 Backed up existing file to: {backup_path}")
        return backup_path
    return None

def main():
    """Main function"""
    print("🤖 OpenAI Model Data Generator")
    print("=" * 50)
    print("This script will:")
    print("1. 📡 Fetch all text/chat models from OpenAI API")
    print("2. 🎯 Filter out non-text models (audio, image, etc.)")
    print("3. 📝 Generate chatgpt_model_data.xml with descriptions")
    print("4. 💾 Replace the existing data file")
    print()
    
    # Get API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        api_key = input("🔑 Enter your OpenAI API key: ").strip()
        if not api_key:
            print("❌ API key is required")
            return
    
    print("📡 Fetching models from OpenAI API...")
    models = get_openai_models(api_key)
    
    if not models:
        print("❌ Failed to fetch models")
        return
    
    print(f"✅ Found {len(models)} text/chat models:")
    for i, model in enumerate(models[:10], 1):
        print(f"   {i}. {model}")
    if len(models) > 10:
        print(f"   ... and {len(models) - 10} more")
    
    print()
    response = input("🔄 Generate XML data file? (y/N): ").lower().strip()
    if response != 'y':
        print("Operation cancelled.")
        return
    
    # Generate XML content
    print("📝 Generating XML content...")
    xml_content = generate_xml_data(models)
    
    # File path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_file = os.path.join(current_dir, 'data', 'chatgpt_model_data.xml')
    
    # Backup existing file
    backup_path = backup_existing_file(data_file)
    
    # Write new file
    try:
        os.makedirs(os.path.dirname(data_file), exist_ok=True)
        with open(data_file, 'w', encoding='utf-8') as f:
            f.write(xml_content)
        
        print(f"✅ Generated XML data file: {data_file}")
        print(f"📊 Contains {len(models)} model records")
        
        # Show preview
        print("\n📋 Preview (first 10 lines):")
        lines = xml_content.split('\n')
        for i, line in enumerate(lines[:10], 1):
            print(f"   {i:2d}: {line}")
        if len(lines) > 10:
            print(f"   ... and {len(lines) - 10} more lines")
        
        print("\n🎉 XML data file generated successfully!")
        print("🔄 Next steps:")
        print("   1. Restart/upgrade your Odoo module")
        print("   2. The models will be automatically loaded")
        print("   3. Use 'Sync OpenAI Models' button to update with latest models")
        
    except Exception as e:
        print(f"❌ Error writing file: {e}")
        if backup_path:
            print(f"💾 Original file backed up to: {backup_path}")

if __name__ == "__main__":
    main()