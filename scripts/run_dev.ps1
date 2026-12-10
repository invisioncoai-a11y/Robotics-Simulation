# Start Native Local Development Servers for Robot Navigation Lab
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Starting Robot Navigation Lab — AI630 Platform" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# Check if MySQL is running
$mysqlCheck = Get-Service -Name *mysql* -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq "Running" }
if (-not $mysqlCheck) {
    Write-Host "[WARNING] MySQL service does not appear to be running. Ensure MySQL 8.0 is started on port 3306." -ForegroundColor Yellow
} else {
    Write-Host "[OK] MySQL service active: $($mysqlCheck.DisplayName)" -ForegroundColor Green
}

# Apply any pending migrations
Write-Host "Running database migrations..." -ForegroundColor Yellow
cd "$PSScriptRoot\..\backend"
alembic upgrade head
python -m app.persistence.seed

Write-Host "Starting FastAPI Backend and React Frontend..." -ForegroundColor Green
Write-Host "Frontend will be available at: http://localhost:5173" -ForegroundColor Cyan
Write-Host "Backend API will be available at: http://localhost:8000/docs" -ForegroundColor Cyan

# Start backend in a new job or window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\..\backend'; uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

# Start frontend in a new job or window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\..\frontend'; npm run dev"

