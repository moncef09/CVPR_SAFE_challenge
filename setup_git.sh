#!/bin/bash

# ==========================================
# Git & GitHub Setup Script
# ==========================================

echo "╔════════════════════════════════════════════╗"
echo "║   Git & GitHub Account Setup               ║"
echo "╚════════════════════════════════════════════╝"
echo ""

# Check if Git is installed
if ! command -v git &> /dev/null; then
    echo "❌ Git is not installed!"
    echo "Install with: sudo apt install git"
    exit 1
fi

echo "✅ Git is installed: $(git --version)"
echo ""

# Step 1: Configure Git Identity
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Step 1: Configure Your Git Identity"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if already configured
CURRENT_NAME=$(git config --global user.name 2>/dev/null)
CURRENT_EMAIL=$(git config --global user.email 2>/dev/null)

if [ -n "$CURRENT_NAME" ] && [ -n "$CURRENT_EMAIL" ]; then
    echo "Current configuration:"
    echo "  Name:  $CURRENT_NAME"
    echo "  Email: $CURRENT_EMAIL"
    echo ""
    read -p "Keep this configuration? (y/n): " KEEP
    if [ "$KEEP" = "y" ] || [ "$KEEP" = "Y" ]; then
        NAME="$CURRENT_NAME"
        EMAIL="$CURRENT_EMAIL"
    else
        read -p "Enter your full name: " NAME
        read -p "Enter your email (same as GitHub): " EMAIL
        git config --global user.name "$NAME"
        git config --global user.email "$EMAIL"
    fi
else
    read -p "Enter your full name: " NAME
    read -p "Enter your email (same as GitHub): " EMAIL
    git config --global user.name "$NAME"
    git config --global user.email "$EMAIL"
fi

echo ""
echo "✅ Git identity configured:"
echo "   Name:  $NAME"
echo "   Email: $EMAIL"
echo ""

# Step 2: Configure Git Settings
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Step 2: Configure Git Settings"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

git config --global init.defaultBranch main
git config --global color.ui auto
git config --global credential.helper 'cache --timeout=3600'

echo "✅ Git settings configured:"
echo "   • Default branch: main"
echo "   • Colored output: enabled"
echo "   • Credential cache: 1 hour"
echo ""

# Step 3: Choose Authentication Method
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Step 3: Choose Authentication Method"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "How do you want to authenticate with GitHub?"
echo "  1) HTTPS with Personal Access Token (recommended for beginners)"
echo "  2) SSH Keys (recommended for advanced users)"
echo "  3) Skip for now (configure later)"
echo ""
read -p "Enter choice (1-3): " AUTH_CHOICE

if [ "$AUTH_CHOICE" = "1" ]; then
    echo ""
    echo "═════════════════════════════════════════"
    echo "  HTTPS with Personal Access Token"
    echo "═════════════════════════════════════════"
    echo ""
    echo "📋 Steps to get your Personal Access Token:"
    echo ""
    echo "1. Open: https://github.com/settings/tokens"
    echo "2. Click 'Generate new token (classic)'"
    echo "3. Give it a name: 'SAFE Challenge - My Laptop'"
    echo "4. Select scope: ✅ repo"
    echo "5. Click 'Generate token'"
    echo "6. Copy the token (you won't see it again!)"
    echo ""
    echo "⚠️  When you push, use this token as your password"
    echo ""
    read -p "Press Enter when you have your token ready..."
    echo ""
    echo "✅ When you push later, Git will ask for:"
    echo "   Username: your_github_username"
    echo "   Password: paste_your_token_here"
    echo ""

elif [ "$AUTH_CHOICE" = "2" ]; then
    echo ""
    echo "═════════════════════════════════════════"
    echo "  SSH Key Setup"
    echo "═════════════════════════════════════════"
    echo ""

    # Check for existing SSH key
    if [ -f "$HOME/.ssh/id_ed25519.pub" ] || [ -f "$HOME/.ssh/id_rsa.pub" ]; then
        echo "✅ SSH key already exists!"
        echo ""
        if [ -f "$HOME/.ssh/id_ed25519.pub" ]; then
            echo "Your public key:"
            cat "$HOME/.ssh/id_ed25519.pub"
        else
            echo "Your public key:"
            cat "$HOME/.ssh/id_rsa.pub"
        fi
        echo ""
        echo "Add this key to GitHub:"
        echo "1. Go to: https://github.com/settings/keys"
        echo "2. Click 'New SSH key'"
        echo "3. Paste the key above"
        echo ""
    else
        echo "Generating new SSH key..."
        ssh-keygen -t ed25519 -C "$EMAIL" -f "$HOME/.ssh/id_ed25519" -N ""

        echo ""
        echo "✅ SSH key generated!"
        echo ""
        echo "Your public key:"
        cat "$HOME/.ssh/id_ed25519.pub"
        echo ""
        echo "📋 Add this key to GitHub:"
        echo "1. Go to: https://github.com/settings/keys"
        echo "2. Click 'New SSH key'"
        echo "3. Copy the key above and paste it"
        echo ""
    fi

    # Start SSH agent
    eval "$(ssh-agent -s)" > /dev/null 2>&1
    ssh-add "$HOME/.ssh/id_ed25519" 2>/dev/null || ssh-add "$HOME/.ssh/id_rsa" 2>/dev/null

    echo "Test connection with: ssh -T git@github.com"
    echo ""
else
    echo ""
    echo "⏭️  Skipping authentication setup"
    echo "   You can configure it later using GIT_SETUP_GUIDE.md"
    echo ""
fi

# Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ Setup Complete!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Git Configuration:"
git config --global --list | grep -E 'user\.|init\.|color\.|credential\.' | sed 's/^/  /'
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  📝 Next Steps"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "1. Create repository on GitHub:"
echo "   https://github.com/new"
echo ""
echo "2. Commit your code:"
echo "   cd '/home/nyuad/Desktop/Bonus_CVPR '"
echo "   git commit -m 'Initial commit: SAFE Challenge 2025'"
echo ""
echo "3. Connect to GitHub:"
if [ "$AUTH_CHOICE" = "2" ]; then
    echo "   git remote add origin git@github.com:USERNAME/REPO-NAME.git"
else
    echo "   git remote add origin https://github.com/USERNAME/REPO-NAME.git"
fi
echo ""
echo "4. Push to GitHub:"
echo "   git push -u origin main"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📚 For detailed help, see: GIT_SETUP_GUIDE.md"
echo ""
