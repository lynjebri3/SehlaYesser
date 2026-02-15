#!/bin/bash

# Smart Warehouse Setup Script
# Installs all dependencies and initializes the system

echo "============================================"
echo "  SMART WAREHOUSE - SETUP SCRIPT"
echo "============================================"
echo ""

# Check Python version
echo "🔍 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Python version: $python_version"

if ! python3 -c 'import sys; exit(0 if sys.version_info >= (3, 8) else 1)'; then
    echo "❌ Python 3.8 or higher required"
    exit 1
fi

echo "✅ Python version OK"
echo ""

# Create virtual environment (optional but recommended)
read -p "📦 Create virtual environment? (y/n): " create_venv

if [ "$create_venv" = "y" ] || [ "$create_venv" = "Y" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    
    echo "Activating virtual environment..."
    source venv/bin/activate
    
    echo "✅ Virtual environment created and activated"
    echo ""
fi

# Upgrade pip
echo "📦 Upgrading pip..."
pip install --upgrade pip
echo ""

# Install requirements
echo "📦 Installing dependencies..."
echo "   This may take a few minutes..."
echo ""

pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ Dependency installation failed"
    exit 1
fi

echo "✅ All dependencies installed"
echo ""

# Create directories
echo "📁 Creating directory structure..."

mkdir -p data/qr_codes
mkdir -p data/rfid_database
mkdir -p database
mkdir -p logs

echo "✅ Directories created"
echo ""

# Generate QR codes
echo "🎨 Generating QR codes..."
python3 utils/generate_qr_codes.py

if [ $? -ne 0 ]; then
    echo "⚠️  QR code generation failed (you can do this later)"
else
    echo "✅ QR codes generated"
fi
echo ""

# Initialize database
echo "💾 Initializing database..."
python3 -c "
from database.db_manager import DatabaseManager
db = DatabaseManager()
print('✅ Database initialized')
db.close()
"

if [ $? -ne 0 ]; then
    echo "⚠️  Database initialization failed"
else
    echo "✅ Database initialized"
fi
echo ""

# Test system
echo "🧪 Running system tests..."
python3 utils/test_system.py

if [ $? -ne 0 ]; then
    echo "⚠️  Some tests failed (system may still work)"
else
    echo "✅ All tests passed"
fi
echo ""

# Summary
echo "============================================"
echo "  SETUP COMPLETE!"
echo "============================================"
echo ""
echo "📌 NEXT STEPS:"
echo ""
echo "1. Print QR codes:"
echo "   - Open: data/qr_codes/PRINT_THIS.png"
echo "   - Print on A4 paper"
echo "   - Cut and stick on products"
echo ""
echo "2. Position camera:"
echo "   - Point at shelves"
echo "   - Ensure all shelves visible"
echo ""
echo "3. Start dashboard:"
echo "   streamlit run dashboard/app.py"
echo ""
echo "4. Open browser:"
echo "   http://localhost:8501"
echo ""
echo "============================================"
echo ""

# Check if in virtual environment
if [ -z "$VIRTUAL_ENV" ] && [ "$create_venv" = "y" ]; then
    echo "⚠️  Remember to activate venv next time:"
    echo "   source venv/bin/activate"
    echo ""
fi

echo "✅ Ready to use!"
echo ""