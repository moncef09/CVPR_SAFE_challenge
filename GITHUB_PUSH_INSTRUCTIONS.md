# GitHub Push Instructions

Follow these steps to push your SAFE Challenge 2025 project to GitHub.

## Step 1: Configure Git (First Time Only)

```bash
# Set your name and email
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"

# Verify configuration
git config --global --list
```

## Step 2: Create GitHub Repository

1. Go to https://github.com and log in
2. Click the "+" icon in top right → "New repository"
3. Repository settings:
   - **Name**: `safe-challenge-2025` (or your preferred name)
   - **Description**: `AI-Generated Image Detection using UniversalFakeDetect - 74.80% accuracy, 270× GPU speedup`
   - **Visibility**: Public or Private (your choice)
   - **DO NOT** initialize with README (we already have one)
4. Click "Create repository"

## Step 3: Commit Your Code

```bash
cd "/home/nyuad/Desktop/Bonus_CVPR "

# Create initial commit
git commit -m "Initial commit: SAFE Challenge 2025 - AI-Generated Image Detection

- Binary classifier with 74.80% accuracy (UniFake optimized)
- GPU-accelerated 4-class pipeline (270x speedup)
- Systematic threshold optimization (t=0.0101)
- Comprehensive documentation and benchmarks
- Production-ready code with clean architecture"
```

## Step 4: Connect to GitHub and Push

```bash
# Add your GitHub repository as remote (replace USERNAME and REPO-NAME)
git remote add origin https://github.com/USERNAME/REPO-NAME.git

# OR if using SSH:
# git remote add origin git@github.com:USERNAME/REPO-NAME.git

# Verify remote
git remote -v

# Push to GitHub
git push -u origin main
```

If prompted for credentials:
- **Username**: Your GitHub username
- **Password**: Use a Personal Access Token (not your GitHub password)
  - Create token at: https://github.com/settings/tokens
  - Permissions needed: `repo` (full control of private repositories)

## Step 5: Verify Upload

1. Go to `https://github.com/USERNAME/REPO-NAME`
2. Verify all files are present:
   - ✅ README.md displays properly
   - ✅ src/ folder contains 3 Python files
   - ✅ docs/ folder contains 4 markdown files
   - ✅ reports/ folder contains LaTeX and PNG
   - ✅ results/ folder contains benchmark results

## Optional: Add Testsets (if not too large)

If you want to include the test dataset metadata:

```bash
git add testsets/tiny_genimage_test.json
git commit -m "Add test dataset metadata"
git push
```

**Note**: Don't commit actual image files (they're gitignored)

## Optional: Add UniversalFakeDetect as Submodule

Instead of asking users to clone UniversalFakeDetect separately:

```bash
git submodule add https://github.com/Yuheng-Li/UniversalFakeDetect.git
git commit -m "Add UniversalFakeDetect as submodule"
git push
```

Now users can clone with:
```bash
git clone --recursive https://github.com/USERNAME/REPO-NAME.git
```

## Troubleshooting

### Authentication Issues

If you get authentication errors, use a Personal Access Token:

1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Give it a name: "SAFE Challenge Push"
4. Select scopes: ✅ repo
5. Click "Generate token"
6. **Copy the token** (you won't see it again!)
7. Use token as password when pushing

### Large Files Warning

If you get warnings about large files (>100MB):
```bash
# Check file sizes
find . -type f -size +50M

# If needed, add to .gitignore
echo "path/to/large/file" >> .gitignore
git rm --cached path/to/large/file
git commit -m "Remove large file from tracking"
```

### Already Initialized Repository

If you get "already exists" error:
```bash
# Remove existing remote
git remote remove origin

# Add new remote
git remote add origin https://github.com/USERNAME/REPO-NAME.git
git push -u origin main
```

## Post-Push Checklist

After successful push, verify on GitHub:

- [ ] README displays correctly with badges
- [ ] Directory structure is clean
- [ ] All documentation renders properly
- [ ] Results files are present
- [ ] LaTeX report is uploaded
- [ ] .gitignore is working (no unwanted files)

## Next Steps

### Add GitHub Actions (Optional)

Create `.github/workflows/test.yml` for automated testing:

```yaml
name: Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.8
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: python -m pytest tests/
```

### Add License

Create `LICENSE` file (MIT recommended):

```bash
# MIT License template
cat > LICENSE << 'EOF'
MIT License

Copyright (c) 2025 Your Name

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
EOF

git add LICENSE
git commit -m "Add MIT License"
git push
```

### Update README with Your Info

Replace placeholders in README.md:
- `[Your Name]` → Your actual name
- `yourusername` → Your GitHub username
- `your.email@example.com` → Your email

```bash
# Edit README.md, then:
git add README.md
git commit -m "Update README with personal info"
git push
```

---

**Quick Reference Commands:**

```bash
# Check status
git status

# Add files
git add <file>

# Commit
git commit -m "message"

# Push
git push

# View commit history
git log --oneline

# View remote
git remote -v
```

Good luck! 🚀
