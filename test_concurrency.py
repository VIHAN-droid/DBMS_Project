import mysql.connector
import threading
import time

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from config import DB_CONFIG

# 1. Setup Data
def setup_test_data():
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    # Insert dummy user
    cursor.execute("INSERT IGNORE INTO User (Name, Email, PasswordHash, Phone) VALUES ('Concurrency Tester', 'test@concurrency.com', 'hash', '1234')")
    cursor.execute("SELECT UserID FROM User WHERE Email='test@concurrency.com'")
    user_id = cursor.fetchone()[0]
    
    # Check if wallet exists, or create
    cursor.execute("SELECT WalletID FROM Wallet WHERE UserID = %s", (user_id,))
    res = cursor.fetchone()
    if res:
        wallet_id = res[0]
    else:
        cursor.execute("INSERT INTO Wallet (UserID, Balance) VALUES (%s, 600)", (user_id,))
        wallet_id = cursor.lastrowid
        
    # Reset wallet to exactly 600
    cursor.execute("UPDATE Wallet SET Balance = 600 WHERE WalletID = %s", (wallet_id,))
    
    # Reset active budget
    cursor.execute("DELETE FROM Budget WHERE UserID = %s", (user_id,))
    cursor.execute("INSERT INTO Budget (UserID, LimitAmount, SpentAmount, StartDate, EndDate, Status) VALUES (%s, 1000, 0, CURDATE() - INTERVAL 1 DAY, CURDATE() + INTERVAL 30 DAY, 'Active')", (user_id,))
    
    # Delete transactions for this wallet
    cursor.execute("DELETE FROM Transaction WHERE WalletID = %s", (wallet_id,))
    
    conn.commit()
    cursor.close()
    conn.close()
    return wallet_id

def concurrent_transaction(wallet_id, thread_id):
    conn = mysql.connector.connect(**DB_CONFIG)
    conn.start_transaction()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # PESSIMISTIC LOCK: Lock wallet
        cursor.execute("SELECT Balance FROM Wallet WHERE WalletID = %s FOR UPDATE", (wallet_id,))
        wallet = cursor.fetchone()
        
        balance = float(wallet["Balance"])
        print(f"Thread {thread_id}: Read Wallet Balance = {balance} INR")
        
        if balance < 500:
            print(f"Thread {thread_id}: INSUFFICIENT FUNDS! Deduction rejected.")
            conn.rollback()
            return

        check_query = """
            SELECT B.LimitAmount, B.SpentAmount 
            FROM Budget B
            JOIN Wallet W ON B.UserID = W.UserID
            WHERE W.WalletID = %s 
              AND B.StartDate <= CURDATE() 
              AND B.EndDate >= CURDATE()
            FOR UPDATE
        """
        cursor.execute(check_query, (wallet_id,))
        budget = cursor.fetchone()
        if budget:
            print(f"Thread {thread_id}: Read Budget Spent = {budget['SpentAmount']} INR")

        # Simulate brief computing delay to maximize theoretical overlap if there were no locks
        time.sleep(0.5)

        # Insert Transaction (trigger handles deductions)
        insert_query = """
        INSERT INTO Transaction (WalletID, CategoryID, Amount, PaymentMode, Status)
        VALUES (%s,1,500,'Wallet Balance','COMPLETED')
        """
        cursor.execute(insert_query, (wallet_id,))
        conn.commit()
        print(f"Thread {thread_id}: DEDUCTED 500 INR. TRANSACTION SUCCESS.")
        
    except Exception as e:
        conn.rollback()
        print(f"Thread {thread_id}: Exception - {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    print("--- Setting up Concurrency Test ---")
    wallet_id = setup_test_data()
    print(f"Test Wallet ID: {wallet_id}. Balance starting at 600 INR.")
    
    threads = []
    
    print("\n--- Starting 5 Concurrent Transactions trying to withdraw 500 INR target exactly at the same time ---")
    # Fire off 5 simultaneous threads
    for i in range(1, 6):
        t = threading.Thread(target=concurrent_transaction, args=(wallet_id, i))
        threads.append(t)
        
    # Start all sequentially (threading practically makes them overlap)
    for t in threads:
        t.start()
        
    # Wait for all to finish
    for t in threads:
        t.join()
        
    # Final check
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT Balance FROM Wallet WHERE WalletID = %s", (wallet_id,))
    final_balance = float(cursor.fetchone()["Balance"])
    
    cursor.execute("SELECT SpentAmount FROM Budget WHERE UserID = (SELECT UserID FROM Wallet WHERE WalletID=%s)", (wallet_id,))
    final_budget = float(cursor.fetchone()["SpentAmount"])
    
    print(f"\n--- Final Result ---")
    print(f"Final Wallet Balance: {final_balance} INR (Expected: 100)")
    print(f"Final Budget Spent: {final_budget} INR (Expected: 500)")
    
    if final_balance >= 0:
        print("PASS: The pessimistic locking successfully prevented a negative balance!")
    else:
        print("FAIL: The wallet dropped below zero. Concurrency exploit successful.")
