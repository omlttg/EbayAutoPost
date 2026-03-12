Write-Host "--- eBay AutoPost Windows Setup ---" -ForegroundColor Cyan
python -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
Write-Host "-----------------------------------" -ForegroundColor Green
Write-Host "Setup complete! Run '.\venv\Scripts\activate' and then 'python src/main.py'"
