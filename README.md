# SmartWallet — A Budget-Guardian Digital Wallet System

A full-stack DBMS project implementing a digital wallet platform with budget enforcement, peer-to-peer money transfers, live cryptocurrency trading, multi-bank account linking, transaction analytics, and concurrency-safe financial operations.

Built with **MySQL** (relational DB with triggers, views, and indexes), **Flask** (Python REST API), and a **vanilla HTML/CSS/JavaScript** frontend.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [Architecture](#architecture)
4. [Tech Stack](#tech-stack)
5. [Project Structure](#project-structure)
6. [Database Design](#database-design)
7. [Triggers & Business Logic](#triggers--business-logic)
8. [API Reference](#api-reference)
9. [Frontend Pages](#frontend-pages)
10. [Setup & Installation](#setup--installation)
11. [Running the Application](#running-the-application)
12. [Concurrency & Safety](#concurrency--safety)
13. [Testing](#testing)
14. [Demo Credentials](#demo-credentials)
15. [Troubleshooting](#troubleshooting)
16. [Future Enhancements](#future-enhancements)

---

## Project Overview

**SmartWallet** is a database-driven digital wallet application that goes beyond storing balances. Its standout feature is the **Budget Guardian** — a real-time spending enforcement layer that warns users before they exceed self-imposed monthly limits, regardless of whether they're paying from their wallet, bank, or crypto holdings.

The system handles four kinds of money simultaneously:
- **Wallet balance** (the primary spendable INR)
- **Linked bank accounts** (multiple per user, used for top-ups and direct payments)
- **Crypto holdings** (BTC, ETH, SOL, ADA, XRP with live INR pricing via CoinGecko)
- **Peer-to-peer transfers** (sending money to other registered users with password-confirmed authorization)

All financial state changes are mediated by SQL triggers, ensuring that wallet deductions, budget tracking, and alert generation cannot be bypassed by application bugs.

---

## Key Features

### Authentication & Onboarding
- Bcrypt password hashing for all user credentials
- Registration requires a valid pre-seeded `DummyBank` account number (simulates KYC-linked onboarding)
- Account is consumed on registration so each dummy bank account can only be claimed once

### Wallet Operations
- View live wallet balance and currency
- Top-up wallet from any linked bank account (atomic deduction + credit + transaction log)

### Transactions
- Create categorized expense transactions (Food, Transport, Shopping, etc.)
- Status tracking: `pending`, `completed`, `failed`
- All wallet-based transactions automatically deduct balance and update active budgets via DB triggers

### Budget Guardian
- Create, edit, and delete time-bound budgets with INR limits
- **Pre-flight check**: Before any expense, transfer, or crypto purchase, the system projects whether the active budget would be exceeded and prompts the user with a confirmation dialog
- Force-override capability for emergency overspending (logged honestly, not hidden)
- Auto-status transitions: `Active` → `Warning` (≥80% used) → `Exceeded` (≥100% used)
- Auto-expiry: budgets past their end date are marked `Finished`

### Crypto Trading
- Live INR pricing pulled from CoinGecko API (with DB fallback if the network is down)
- Buy crypto using wallet balance OR direct bank transfer
- Sell crypto into wallet balance at current market rate
- Portfolio view with quantity, symbol, and current valuation

### Peer-to-Peer Transfers
- Send money to other users by their User ID (e.g. `USER-5`)
- Pay via Wallet, Bank, OR Crypto holdings (auto-calculates crypto quantity needed at current INR price)
- **Password re-confirmation** in a Google-Pay-style modal before any transfer goes through
- Both sender and recipient receive a transaction log entry

### Analytics Dashboard
- Total Net Worth aggregation (Wallet + Bank + Crypto at live prices)
- Category-wise spending breakdown (bar chart)
- Budget Limit vs. Spent comparison across all budgets (grouped bar chart)

### Alerts System
- Auto-generated alerts when a budget crosses 80% (Warning) or 100% (Exceeded)
- Read/unread tracking with a mark-as-read endpoint

---

## Architecture

```
┌─────────────────────┐       HTTP/JSON       ┌──────────────────────┐       MySQL Conn.      ┌────────────────────┐
│   Browser (HTML +   │  ◄─────────────────►  │   Flask API Server   │  ◄──────────────────►  │   MySQL Database   │
│   Vanilla JS + CSS) │      (CORS-enabled)   │   (Blueprints +      │     (Triggers do       │   smartwalletdb    │
│                     │                       │    bcrypt + Decimal) │      heavy lifting)    │                    │
└─────────────────────┘                       └──────────────────────┘                        └────────────────────┘
         │                                              │                                              │
         │                                              │                                              ├─ User
         │                                              │                                              ├─ Wallet
         │                                              │                                              ├─ BankAccount
         │                                              ├─ /auth                                       ├─ Transaction
         │                                              ├─ /wallet                                     ├─ Budget
         │                                              ├─ /transaction                                ├─ Alert
         │                                              ├─ /budget                                     ├─ SupportedCrypto
         │                                              ├─ /crypto                                     ├─ CryptoAsset
         │                                              ├─ /analytics                                  ├─ Category
         │                                              └─ /transfer                                   └─ DummyBank
         │                                                       │
         │                                                       └──► CoinGecko API (live crypto INR prices)
         └─── localStorage stores userID for session persistence
```

Three-tier separation: presentation (browser), application (Flask REST), persistence (MySQL with triggers).

---

## Tech Stack

| Layer       | Technology                                                                 |
|-------------|----------------------------------------------------------------------------|
| Database    | MySQL 8.x with triggers, views, indexes, foreign keys, `FOR UPDATE` locks  |
| Backend     | Python 3.x, Flask, Flask-CORS, mysql-connector-python, bcrypt, requests    |
| Frontend    | HTML5, CSS3 (Inter font, gradient theme), vanilla JavaScript, Chart.js     |
| External    | CoinGecko Simple Price API (for live INR crypto prices)                    |
| Testing     | Custom Python threading harness for concurrency verification               |

---

## Project Structure

```
DBMS_Project/
├── README.md
├── test_concurrency.py            # Pessimistic-locking concurrency test
│
├── backend/
│   ├── main.py                    # Flask app entry + blueprint registration + IST JSON provider
│   ├── config.py                  # DB credentials (localhost/root/India@123/smartwalletdb)
│   ├── db.py                      # MySQL connection helper (sets IST timezone)
│   └── routes/
│       ├── auth.py                # /register, /login, /user/<id>
│       ├── wallet.py              # /wallet/<user_id>, /wallet/topup, /bankaccount/<user_id>
│       ├── transaction.py         # /transaction (POST), /transactions/<wallet_id>
│       ├── budget.py              # /budget CRUD + /alerts read/list
│       ├── crypto.py              # /crypto/prices, /crypto/<wallet_id>, /crypto/buy, /crypto/sell
│       ├── transfer.py            # /transfer (P2P with password verification)
│       └── analytics.py           # /analytics/<user_id>, /analytics/budget/<id>, /analytics/networth/<id>
│
├── database/
│   ├── schema.sql                 # Tables, indexes, view, default seed data (categories, cryptos)
│   ├── seed.sql                   # 20 demo users, wallets, banks, budgets, crypto holdings, transactions
│   └── triggers.sql               # Wallet deduction, budget tracking, alert generation
│
└── frontend/
    ├── login.html / register.html
    ├── dashboard.html             # Balance + banks + budgets + alerts + recent txns
    ├── transactions.html          # Full transaction history table
    ├── crypto.html                # Buy/sell + portfolio
    ├── budget.html                # Create/edit/delete budgets
    ├── analytics.html             # Net worth + Chart.js visualizations
    ├── transfer.html              # P2P payment gateway with security modal
    │
    ├── css/styles.css             # Single shared stylesheet (light theme, Inter font)
    └── js/
        ├── api.js                 # Centralized fetch wrapper (apiRequest helper)
        ├── auth.js                # logout()
        ├── login.js / register.js
        ├── dashboard.js
        ├── transactions.js
        ├── crypto.js
        ├── budget.js
        ├── analytics.js
        └── transfer.js            # Modal logic + force-override budget flow
```

---

## Database Design

### Entity-Relationship Summary

```
User (1) ──┬─< (N) Wallet           (each user has one primary wallet)
           ├─< (N) BankAccount      (multiple banks per user)
           └─< (N) Budget           (multiple budgets over time)

Wallet (1) ──┬─< (N) Transaction
             └─< (N) CryptoAsset >── (N) SupportedCrypto

Budget (1) ──< (N) Alert

Category (1) ──< (N) Transaction
DummyBank        (standalone — consumed on registration)
```

### Tables

| Table              | Purpose                                                                            |
|--------------------|------------------------------------------------------------------------------------|
| `User`             | Login credentials (bcrypt-hashed), name, email, phone                              |
| `Wallet`           | Per-user INR balance, currency, last-updated timestamp                             |
| `BankAccount`      | Linked external bank accounts (name, IFSC, account number, balance)                |
| `DummyBank`        | Pre-seeded accounts available for new registrations (consumed on signup)           |
| `Category`         | Expense categories with priority levels (Food, Transport, Crypto Purchase, etc.)   |
| `Transaction`      | Every financial event: expenses, top-ups, crypto buys/sells, transfers            |
| `Budget`           | Time-bound spending limits with auto-tracked spent amount and status               |
| `Alert`            | Auto-generated warnings linked to budgets                                          |
| `SupportedCrypto`  | Master list of tradable cryptos with live INR market price                         |
| `CryptoAsset`      | User holdings (wallet ↔ crypto with quantity)                                      |

### View

`UserBalances` — quick join of users with their wallet balance and currency.

### Indexes

Strategic indexes on `User.Email`, `Wallet.UserID`, `Transaction.WalletID`, `Transaction.CategoryID`, and `Transaction.TransactionDate` for fast lookups on the dashboard and analytics queries.

---

## Triggers & Business Logic

Two triggers automate all the safety-critical bookkeeping so application bugs cannot leave the DB in an inconsistent state:

### 1. `trg_transaction_after_insert` (AFTER INSERT ON Transaction)

When a transaction with `Status = 'COMPLETED'` is inserted:
- **Wallet deduction**: If `PaymentMode = 'Wallet Balance'`, subtract `Amount` from the wallet.
- **Budget tracking**: If the payment mode is an actual expense (`Wallet Balance`, `Crypto Transfer`, or `Bank Transfer`) AND the category is not "Wallet Top-Up" AND it's not a "Received Transfer", add `Amount` to the `SpentAmount` of any currently-active budget for the user.

This means routes only need to `INSERT` a transaction row — the trigger handles the wallet math automatically and atomically.

### 2. `trg_budget_status_update` (BEFORE UPDATE ON Budget)

Whenever `SpentAmount` changes:
- ≥ 100% of limit → status flips to `Exceeded` and an `Alert` row is created
- ≥ 80% of limit → status becomes `Warning` and an `Alert` is created (only on the first crossing)
- < 80% → status returns to `Active`

Alerts are written *inside the trigger*, so the user always gets notified the moment thresholds are crossed.

---

## API Reference

All endpoints are JSON-based and rooted at `http://127.0.0.1:5000`.

### Authentication

| Method | Endpoint           | Body                                                                  | Description                          |
|--------|--------------------|-----------------------------------------------------------------------|--------------------------------------|
| POST   | `/register`        | `{name, email, password, phone, account_number}`                      | Sign up using a `DummyBank` account  |
| POST   | `/login`           | `{email, password}`                                                   | Returns user object on success       |
| GET    | `/user/<user_id>`  | —                                                                     | Fetch user profile                   |

### Wallet & Banks

| Method | Endpoint                          | Body                                       | Description                       |
|--------|-----------------------------------|--------------------------------------------|-----------------------------------|
| GET    | `/wallet/<user_id>`               | —                                          | Get wallet details                |
| POST   | `/wallet/topup`                   | `{wallet_id, amount, account_id}`          | Bank → wallet transfer            |
| GET    | `/bankaccount/<user_id>`          | —                                          | List linked bank accounts         |

### Transactions

| Method | Endpoint                          | Body                                                          | Description                                     |
|--------|-----------------------------------|---------------------------------------------------------------|-------------------------------------------------|
| POST   | `/transaction`                    | `{wallet_id, category_id, amount, force?}`                    | Create a wallet expense (with budget check)     |
| GET    | `/transactions/<wallet_id>`       | —                                                             | Full transaction history                        |

### Budgets & Alerts

| Method | Endpoint                          | Body                                                          | Description                                     |
|--------|-----------------------------------|---------------------------------------------------------------|-------------------------------------------------|
| GET    | `/budget/<user_id>`               | —                                                             | List budgets (auto-marks expired as Finished)   |
| POST   | `/budget`                         | `{user_id, limit_amount, start_date, end_date}`               | Create budget                                   |
| PUT    | `/budget/<budget_id>`             | `{limit_amount}`                                              | Update limit (rejects if below already-spent)   |
| DELETE | `/budget/<budget_id>`             | —                                                             | Delete budget + cascade alerts                  |
| GET    | `/alerts/<user_id>`               | —                                                             | All alerts for user                             |
| PUT    | `/alerts/read/<alert_id>`         | —                                                             | Mark alert as read                              |

### Crypto

| Method | Endpoint                          | Body                                                                              | Description                                   |
|--------|-----------------------------------|-----------------------------------------------------------------------------------|-----------------------------------------------|
| GET    | `/crypto/prices`                  | —                                                                                 | Refresh live prices from CoinGecko + return   |
| GET    | `/crypto/<wallet_id>`             | —                                                                                 | User's crypto portfolio                       |
| POST   | `/crypto/buy`                     | `{wallet_id, crypto_id, quantity, payment_mode, account_id?, force?}`             | Buy crypto via wallet or bank                 |
| POST   | `/crypto/sell`                    | `{wallet_id, crypto_id, quantity}`                                                | Sell crypto into wallet                       |

### Transfers (P2P)

| Method | Endpoint     | Body                                                                                                   | Description                                              |
|--------|--------------|--------------------------------------------------------------------------------------------------------|----------------------------------------------------------|
| POST   | `/transfer`  | `{sender_id, recipient_id, payment_via, amount, password, category_id, asset_id?, force?}`             | P2P transfer via wallet/bank/crypto with password check  |

### Analytics

| Method | Endpoint                          | Description                                                |
|--------|-----------------------------------|------------------------------------------------------------|
| GET    | `/analytics/<user_id>`            | Category-wise spending totals                              |
| GET    | `/analytics/budget/<user_id>`     | All budgets with spent vs. limit data                      |
| GET    | `/analytics/networth/<user_id>`   | Wallet + Bank + Crypto valuation in INR                    |

---

## Frontend Pages

| Page                  | Highlights                                                                                          |
|-----------------------|-----------------------------------------------------------------------------------------------------|
| `login.html`          | Email + password, redirects to dashboard, stores `userID` in `localStorage`                         |
| `register.html`       | Requires Name, Email, Phone, **Bank Account Number** (must match a `DummyBank` entry), Password    |
| `dashboard.html`      | Balance card, bank accounts, budget progress bars (color-coded), recent alerts, recent 5 txns       |
| `transactions.html`   | Filterable transaction history table with category, amount, payment mode, date, status              |
| `crypto.html`         | Buy form (Wallet or Bank), Sell form, portfolio table, live price refresh                           |
| `budget.html`         | Create form + table of all budgets with Edit Limit / Delete actions                                  |
| `analytics.html`      | Net worth card + Chart.js bar charts for spending categories and budget usage                       |
| `transfer.html`       | Recipient ID + payment method + amount → modal asks for password before submitting                   |

All pages share `css/styles.css` (light theme, Inter font, `#4C6FFF` accent, gradient buttons, blurred modal overlays).

---

## Setup & Installation

### Prerequisites
- Python 3.8 or higher
- MySQL Server 8.x
- A modern web browser
- (Optional) Live internet connection for CoinGecko price refresh

### Step 1: Clone the Repository

```bash
git clone <your-repo-url>
cd DBMS_Project
```

### Step 2: Set Up the Database

Log into MySQL and create the database:

```sql
CREATE DATABASE smartwalletdb;
USE smartwalletdb;
```

Then run the SQL files **in this order**:

```bash
mysql -u root -p smartwalletdb < database/schema.sql
mysql -u root -p smartwalletdb < database/triggers.sql
mysql -u root -p smartwalletdb < database/seed.sql
```

> ⚠️ The schema file drops all existing tables — only run it on a fresh database.

### Step 3: Configure Database Credentials

Open `backend/config.py` and update if your MySQL credentials differ from the defaults:

```python
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "India@123",      # ← change this
    "database": "smartwalletdb"
}
```

### Step 4: Install Python Dependencies

```bash
pip install flask flask-cors mysql-connector-python bcrypt requests
```

(Or create a `requirements.txt` with those five packages and `pip install -r requirements.txt`.)

---

## Running the Application

### Start the Flask Backend

```bash
cd backend
python main.py
```

The API will boot at `http://127.0.0.1:5000` in debug mode.

### Open the Frontend

Open `frontend/login.html` directly in your browser, **or** serve the folder via a simple HTTP server for cleaner URLs:

```bash
cd frontend
python -m http.server 8000
```

Then visit `http://127.0.0.1:8000/login.html`.

> 💡 The frontend uses `localStorage` for session persistence, so closing the tab doesn't log you out. Use the Logout link to clear the session.

---

## Concurrency & Safety

Financial systems must handle concurrent requests without losing or duplicating money. SmartWallet uses **pessimistic locking** at the row level:

```sql
SELECT Balance FROM Wallet WHERE WalletID = %s FOR UPDATE;
```

This is used in `/transaction`, `/wallet/topup`, `/crypto/buy`, `/crypto/sell`, and `/transfer`. The `FOR UPDATE` clause holds a write lock on the wallet (and budget, and crypto asset rows) for the duration of the surrounding transaction, serializing concurrent attempts so no two requests can read the same balance and both withdraw against it.

Combined with `conn.start_transaction()` and explicit `conn.commit()` / `conn.rollback()` blocks, this guarantees:

1. **No race conditions** on wallet deductions
2. **No double-spending** even if two browser tabs hit "Pay" simultaneously
3. **Atomic multi-step transfers** — sender deduction, recipient credit, and both transaction logs all succeed or all roll back

---

## Testing

A standalone concurrency stress test is included at `test_concurrency.py`. It:

1. Creates a test user with a wallet seeded at 600 INR
2. Creates an active budget with a 1000 INR limit
3. Spawns **5 simultaneous threads** all trying to deduct 500 INR
4. Verifies that exactly **one** transaction succeeds and the balance never goes negative

Run it with:

```bash
python test_concurrency.py
```

Expected output:

```
Final Wallet Balance: 100 INR (Expected: 100)
Final Budget Spent: 500 INR (Expected: 500)
PASS: The pessimistic locking successfully prevented a negative balance!
```

---

## Demo Credentials

The seed file creates 20 demo users. All share the same password (since the bcrypt hash in `seed.sql` is identical across rows).

| Email                  | Password   | Notes                                  |
|------------------------|------------|----------------------------------------|
| `aarav@wallet.com`     | `password` | UserID 1, wallet 5000 INR, has budget  |
| `vihaan@wallet.com`    | `password` | UserID 2, wallet 12000 INR             |
| `riya@wallet.com`      | `password` | UserID 11                              |

> 🔐 If the placeholder password doesn't work, regenerate the bcrypt hash for `"password"` and update the seed SQL — bcrypt salts vary by environment.

### Available Dummy Bank Accounts (for new registrations)

`DBNK1001`, `DBNK1002`, `DBNK1003`, `DBNK1004`, `DBNK1005`

Use these as the "Bank Account Number" when registering a new account. Each is consumed after a single successful registration.

---

## Troubleshooting

| Problem                                              | Likely Cause / Fix                                                                            |
|------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| `Database connection error` on startup               | Check `backend/config.py` matches your MySQL credentials and that the MySQL server is running |
| `Account does not exist` during registration         | The DummyBank account number was already used, or doesn't match a seeded row                  |
| Crypto prices show as 0                              | CoinGecko request failed (rate-limited or no internet) — prices remain at last cached values  |
| CORS errors in browser console                       | Confirm the Flask server is running and `flask-cors` is installed                             |
| Budget didn't update after a transaction             | Check that `triggers.sql` was actually applied — `SHOW TRIGGERS;` in MySQL should list 2      |
| Login succeeds in API but page doesn't redirect      | The frontend expects `data.user.UserID` — check browser console for the actual response shape |
| "Insufficient funds" when balance looks correct      | Concurrent transaction may be holding a lock — refresh after a second                         |

---

## Future Enhancements

Ideas for extending the project:

- **JWT-based authentication** instead of `localStorage` session
- **Recurring budgets** (monthly auto-renewal)
- **Transaction categorization via ML** based on merchant name
- **Multi-currency wallets** beyond INR
- **Email/SMS notifications** for budget alerts
- **Spending forecasts** using historical category data
- **Group expenses** and bill splitting between users
- **Admin dashboard** for monitoring system-wide statistics
- **Rate limiting** on the CoinGecko proxy to avoid hitting their free-tier limits
- **Database migrations** instead of drop-and-recreate schema

---

## License

This project was built for academic purposes as part of a DBMS course. Feel free to fork and adapt.

---

## Acknowledgments

- **CoinGecko** for the free crypto price API
- **Chart.js** for clean, responsive analytics visualizations
- **Inter** font by Rasmus Andersson
- The Flask, MySQL, and bcrypt maintainer communities

---

*Built with ❤️ and a healthy respect for ACID compliance.*
