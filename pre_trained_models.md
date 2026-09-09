git clone https://github.com/username/MavenWebApp.git
cd MavenWebApp
git status
git remote -v
git branch -a
git checkout -b feature/login
git branch
git add .
git status
git commit -m "Add login feature and contributing guide"
git fetch origin
git rebase origin/main
git revert <commit-id>
git rm --cached password.txt
echo password.txt >> .gitignore
git add .gitignore
git commit -m "Remove password file from tracking"
git diff main..feature/login --name-only
git log main..feature/login --oneline
git log feature/login..main --oneline
git checkout main
git pull origin main
git merge feature/login
git push origin main
git status
