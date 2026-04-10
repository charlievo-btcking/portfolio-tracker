# 📊 Portfolio Tracker — Setup Guide

## Quick Start (5 phút)

### Bước 1 — Cài Python
- Vào https://python.org → Download Python 3.11 trở lên
- Cài đặt bình thường (tick "Add to PATH" nếu dùng Windows)

### Bước 2 — Tải file về máy
Tạo thư mục `portfolio-tracker` ở Desktop, copy 2 files vào:
- `app.py`
- `requirements.txt`

### Bước 3 — Mở  / Command Prompt
```bash
# Mac: mở , gõ:
cd ~/Desktop/portfolio-tracker

# Windows: mở Command Prompt, gõ:
cd C:\Users\TênCủaBạn\Desktop\portfolio-tracker
```

### Bước 4 — Cài thư viện
```bash
pip install -r requirements.txt
```

### Bước 5 — Chạy app
```bash
streamlit run app.py
```
→ Browser tự mở tại **http://localhost:8501**

---

## Cách dùng

### Nhập holdings của bạn
- Mở sidebar bên trái (click mũi tên ☰)
- Mỗi asset có: Name, Ticker, Type, Quantity, ACB (USD), Target %
- Tổng Target % phải = 100%
- Data tự động lưu vào file `portfolio.json`

### Ticker symbols
| Asset | Ticker |
|-------|--------|
| Microsoft | MSFT |
| Nvidia | NVDA |
| Bitcoin ETF (Blackrock) | IBIT |
| Ethereum ETF (Blackrock) | ETHA |
| Chainlink | LINK |
| Solana | SOL |
| USD/CAD rate | tự động fetch |

### Alert thresholds
- **Stocks** (MSFT, NVDA): cảnh báo khi drift > ±10 percentage points
- **Crypto** (IBIT, ETHA, LINK, SOL): cảnh báo khi drift > ±50 percentage points

### Auto-refresh
Tick vào "Auto-refresh every 60 seconds" để giá tự cập nhật

---

## Nếu gặp lỗi

**Lỗi "ModuleNotFoundError":**
```bash
pip install streamlit yfinance pandas plotly requests
```

**Giá không load được:**
- Kiểm tra kết nối internet
- yfinance có thể bị Yahoo Finance block tạm thời → đợi vài phút rồi refresh

**Port đã được dùng:**
```bash
streamlit run app.py --server.port 8502
```

---

## Cấu trúc files
```
portfolio-tracker/
├── app.py              ← App chính
├── requirements.txt    ← Thư viện cần cài
├── portfolio.json      ← Data của bạn (tự tạo khi chạy lần đầu)
└── README.md           ← File này
```
