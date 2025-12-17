# Git & GitHub Setup Guide

Complete guide to set up Git on your machine and connect it to your GitHub account.

## Method 1: HTTPS with Personal Access Token (Recommended for Beginners)

### Step 1: Configure Git Identity

```bash
# Set your name (will appear in commits)
git config --global user.name "Your Name"

# Set your email (use the same email as your GitHub account)
git config --global user.email "your.email@example.com"

# Verify configuration
git config --global --list
```

**Example:**
```bash
git config --global user.name "John Doe"
git config --global user.email "john.doe@gmail.com"
```

### Step 2: Create a Personal Access Token (PAT)

1. **Go to GitHub Settings**:
   - Visit: https://github.com/settings/tokens
   - Or: Click your profile picture → Settings → Developer settings → Personal access tokens → Tokens (classic)

2. **Generate New Token**:
   - Click "Generate new token (classic)"
   - **Note**: Give it a descriptive name (e.g., "SAFE Challenge - My Laptop")
   - **Expiration**: Choose duration (recommend: 90 days or No expiration)
   - **Select scopes**:
     - ✅ `repo` (Full control of private repositories)
     - ✅ `workflow` (if you plan to use GitHub Actions)
   - Click "Generate token" at the bottom

3. **Copy the Token**:
   - ⚠️ **IMPORTANT**: Copy the token immediately!
   - You won't be able to see it again
   - Save it somewhere safe (password manager recommended)

### Step 3: Test Your Setup

```bash
# Go to your project
cd "/home/nyuad/Desktop/Bonus_CVPR "

# Add GitHub as remote (replace YOUR_USERNAME and REPO_NAME)
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git

# Try to push
git push -u origin main
```

When prompted:
- **Username**: Your GitHub username
- **Password**: Paste your Personal Access Token (not your GitHub password!)

### Step 4: Save Credentials (Optional)

To avoid entering token every time:

```bash
# Store credentials permanently (in plain text - secure your machine!)
git config --global credential.helper store

# OR cache for 1 hour (more secure)
git config --global credential.helper 'cache --timeout=3600'
```

After this, push once with your token, and Git will remember it.

---

## Method 2: SSH Keys (Recommended for Advanced Users)

SSH is more secure and convenient - no need to enter passwords!

### Step 1: Check for Existing SSH Keys

```bash
# Check if you already have SSH keys
ls -la ~/.ssh

# Look for files like:
# id_rsa.pub or id_ed25519.pub (public key)
# id_rsa or id_ed25519 (private key)
```

### Step 2: Generate New SSH Key (if needed)

```bash
# Generate SSH key (use your GitHub email)
ssh-keygen -t ed25519 -C "your.email@example.com"

# Press Enter to accept default location: ~/.ssh/id_ed25519
# Enter a passphrase (optional but recommended)
```

**For older systems without ed25519:**
```bash
ssh-keygen -t rsa -b 4096 -C "your.email@example.com"
```

### Step 3: Start SSH Agent

```bash
# Start the SSH agent
eval "$(ssh-agent -s)"

# Add your SSH key
ssh-add ~/.ssh/id_ed25519
```

### Step 4: Add SSH Key to GitHub

```bash
# Copy your public key to clipboard
cat ~/.ssh/id_ed25519.pub

# This will print something like:
# ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJl3dIeudNqd0DPMRD6OIh65A9pu9yBl your.email@example.com
```

**On GitHub:**
1. Go to: https://github.com/settings/keys
2. Click "New SSH key"
3. **Title**: Give it a name (e.g., "My Laptop")
4. **Key**: Paste the entire public key (from the cat command above)
5. Click "Add SSH key"

### Step 5: Test SSH Connection

```bash
# Test connection to GitHub
ssh -T git@github.com

# You should see:
# Hi USERNAME! You've successfully authenticated, but GitHub does not provide shell access.
```

### Step 6: Configure Git for SSH

```bash
cd "/home/nyuad/Desktop/Bonus_CVPR "

# Add remote using SSH URL (replace YOUR_USERNAME and REPO_NAME)
git remote add origin git@github.com:YOUR_USERNAME/REPO_NAME.git

# OR if you already added HTTPS, change it:
git remote set-url origin git@github.com:YOUR_USERNAME/REPO_NAME.git

# Push
git push -u origin main
```

---

## Quick Verification Checklist

After setup, verify everything works:

```bash
# 1. Check Git identity
git config --global user.name
git config --global user.email

# 2. Check remote URL
cd "/home/nyuad/Desktop/Bonus_CVPR "
git remote -v

# 3. Try a test push
git push -u origin main
```

---

## Common Issues & Solutions

### Issue 1: "Permission denied (publickey)"

**Solution for HTTPS:**
- Make sure you're using a Personal Access Token, not your password
- Verify token has `repo` permissions
- Try: `git credential reject` then push again

**Solution for SSH:**
```bash
# Check if SSH key is added
ssh-add -l

# If not, add it
ssh-add ~/.ssh/id_ed25519

# Test connection
ssh -T git@github.com
```

### Issue 2: "Authentication failed"

**For HTTPS:**
```bash
# Clear stored credentials
git credential reject

# Then push again and enter token when prompted
git push
```

### Issue 3: "fatal: remote origin already exists"

```bash
# Remove existing remote
git remote remove origin

# Add correct remote
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git
```

### Issue 4: "Support for password authentication was removed"

GitHub no longer accepts passwords! You must use:
- Personal Access Token (for HTTPS)
- SSH keys (for SSH)

---

## Recommended Configuration

Set up some useful Git configurations:

```bash
# Set default branch name to 'main'
git config --global init.defaultBranch main

# Enable colored output
git config --global color.ui auto

# Set default editor (choose one)
git config --global core.editor "nano"  # Simple editor
# git config --global core.editor "vim"   # Advanced editor
# git config --global core.editor "code --wait"  # VS Code

# Show more information in status
git config --global status.showUntrackedFiles all

# Enable credential caching (15 minutes)
git config --global credential.helper 'cache --timeout=900'
```

---

## Full Setup Script

Copy and paste this entire script (replace placeholders):

```bash
#!/bin/bash

# === Git & GitHub Setup Script ===

# Step 1: Configure Git identity
read -p "Enter your full name: " NAME
read -p "Enter your email (same as GitHub): " EMAIL

git config --global user.name "$NAME"
git config --global user.email "$EMAIL"

# Step 2: Set default branch to main
git config --global init.defaultBranch main

# Step 3: Enable helpful settings
git config --global color.ui auto
git config --global credential.helper 'cache --timeout=3600'

# Step 4: Verify configuration
echo ""
echo "=== Git Configuration ==="
git config --global --list

echo ""
echo "✅ Git is configured!"
echo ""
echo "Next steps:"
echo "1. Create repository on GitHub"
echo "2. Get Personal Access Token: https://github.com/settings/tokens"
echo "3. Run: cd '/home/nyuad/Desktop/Bonus_CVPR ' && git push -u origin main"
```

**To use:**
```bash
# Save as setup_git.sh
chmod +x setup_git.sh
./setup_git.sh
```

---

## What You Need for First Push

1. ✅ Git configured with your name and email
2. ✅ GitHub repository created
3. ✅ Personal Access Token (HTTPS) OR SSH key added (SSH)
4. ✅ Remote configured in your project

Then just run:
```bash
cd "/home/nyuad/Desktop/Bonus_CVPR "
git push -u origin main
```

---

## Security Best Practices

### For Personal Access Tokens:
- ✅ Store in password manager
- ✅ Set expiration dates
- ✅ Use minimal required permissions
- ✅ Revoke tokens you no longer use
- ❌ Never commit tokens to Git
- ❌ Never share tokens

### For SSH Keys:
- ✅ Use passphrase on private key
- ✅ Keep private key secure (never share)
- ✅ Use different keys for different machines
- ✅ Add keys to ssh-agent
- ❌ Never commit private keys

---

## Alternative: GitHub Desktop (GUI)

If you prefer a graphical interface:

1. **Download GitHub Desktop**: https://desktop.github.com/
2. **Install and sign in** with your GitHub account
3. **Add repository**:
   - File → Add Local Repository
   - Choose: `/home/nyuad/Desktop/Bonus_CVPR `
4. **Commit and push** using the GUI

---

## Testing Your Setup

Run this to verify everything:

```bash
cd "/home/nyuad/Desktop/Bonus_CVPR "

echo "=== Checking Git Configuration ==="
git config --global user.name
git config --global user.email

echo ""
echo "=== Checking Remote ==="
git remote -v

echo ""
echo "=== Checking Git Status ==="
git status

echo ""
echo "If everything looks good, you're ready to push!"
echo "Run: git push -u origin main"
```

---

## Need Help?

- **GitHub Docs**: https://docs.github.com/en/get-started
- **Git Docs**: https://git-scm.com/doc
- **Test SSH**: `ssh -T git@github.com`
- **Test HTTPS**: Try pushing and check error messages

Good luck! 🚀
