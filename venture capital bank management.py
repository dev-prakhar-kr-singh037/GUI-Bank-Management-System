import customtkinter as ctk
from tkinter import messagebox
import mysql.connector

# --- 1. Database Configuration ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '0319',
    'database': 'bank_db'
}

# --- 2. Database Manager Class (DBManager) ---
class DBManager:
    """Handles all interaction with the MySQL database."""
    def __init__(self):
        self.conn = None
        self.cursor = None
        self.create_table_if_not_exists()

    def connect(self):
        """Establishes the database connection."""
        try:
            self.conn = mysql.connector.connect(**DB_CONFIG)
            self.cursor = self.conn.cursor(dictionary=True)
            return True
        except mysql.connector.Error as err:
            print(f"❌ Database Connection Error: {err}")
            messagebox.showerror("DB Error", "Could not connect to the database. Check console for details.")
            return False

    def close(self):
        """Closes the database connection."""
        if self.conn and self.conn.is_connected():
            self.cursor.close()
            self.conn.close()

    def create_table_if_not_exists(self):
        """Creates the accounts table and ensures column structure."""
        if not self.connect(): return

        try:
            self.cursor.execute("SHOW COLUMNS FROM accounts LIKE 'City'")
            if self.cursor.fetchone():
                print("⚠️ Found 'City' column. Renaming it to 'Address'...")
                alter_table_query = "ALTER TABLE accounts CHANGE City Address VARCHAR(30)"
                self.cursor.execute(alter_table_query)
                self.conn.commit()
                print("✅ Column 'City' successfully renamed to 'Address' VARCHAR(30).")

            # Ensures the main table structure
            create_table_query = """
            CREATE TABLE IF NOT EXISTS accounts (
                Account_No VARCHAR(10) PRIMARY KEY,
                Name VARCHAR(100) NOT NULL,
                Pin VARCHAR(4) NOT NULL,
                Balance DECIMAL(10, 2) DEFAULT 0.00,
                Address VARCHAR(30),
                Contact VARCHAR(15)
            )
            """
            self.cursor.execute(create_table_query)
            self.conn.commit()
            print("✅ 'accounts' table with 'Address' column ensured.")
        except mysql.connector.Error as err:
            print(f"❌ Table/Column Update Error: {err}")
        finally:
            self.close()

    def login_account(self, acc_no, pin):
        """Checks account credentials and returns account data if successful."""
        if not self.connect(): return None

        query = "SELECT * FROM accounts WHERE Account_No = %s AND Pin = %s"
        self.cursor.execute(query, (acc_no, pin))
        account = self.cursor.fetchone()
        self.close()
        return account

    def get_account_details(self, acc_no):
        """Fetches all details for a given account number."""
        if not self.connect(): return None

        query = "SELECT Account_No, Name, Balance, Address, Contact, Pin FROM accounts WHERE Account_No = %s"
        self.cursor.execute(query, (acc_no,))
        details = self.cursor.fetchone()
        self.close()
        return details

    def update_balance(self, acc_no, new_balance):
        """Updates the balance for an account."""
        if not self.connect(): return False

        try:
            query = "UPDATE accounts SET Balance = %s WHERE Account_No = %s"
            self.cursor.execute(query, (new_balance, acc_no))
            self.conn.commit()
            return True
        except mysql.connector.Error as err:
            print(f"❌ Balance Update Error: {err}")
            self.conn.rollback()
            return False
        finally:
            self.close()

    def update_account_data(self, acc_no, new_pin, new_contact, new_address):
        """Updates the user's PIN, Contact, and Address."""
        if not self.connect(): return False

        try:
            query = """
            UPDATE accounts
            SET Pin = %s, Contact = %s, Address = %s
            WHERE Account_No = %s
            """
            self.cursor.execute(query, (new_pin, new_contact, new_address, acc_no))
            self.conn.commit()
            return True
        except mysql.connector.Error as err:
            print(f"❌ Data Update Error: {err}")
            self.conn.rollback()
            return False
        finally:
            self.close()


# --- 3. CustomTkinter GUI Class ---

class BankApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # CTK Setup
        self.title("🏦 Venture Capital Bank")
        self.geometry("800x500")
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.db_manager = DBManager()
        self.current_account = None

        # --- Frame Switching Setup ---
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill='both', expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.login_frame = self.create_login_frame(self.container)
        self.dashboard_frame = self.create_dashboard_frame(self.container)
        self.update_profile_frame = self.create_update_profile_frame(self.container)

        self.show_frame(self.login_frame)

    # --- Frame Management ---
    def show_frame(self, frame):
        frame.grid(row=0, column=0, sticky="nsew")
        frame.tkraise()

    # ==================================
    # === A. Login Frame Creation ===
    # ==================================

    def create_login_frame(self, parent):
        frame = ctk.CTkFrame(parent, corner_radius=10)

        ctk.CTkLabel(frame, text="Account Login", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=30)

        ctk.CTkLabel(frame, text="Account No:").pack(pady=(10, 0))
        self.acc_no_entry = ctk.CTkEntry(frame, width=250, placeholder_text="Enter Account Number")
        self.acc_no_entry.pack(pady=5)

        ctk.CTkLabel(frame, text="PIN:").pack(pady=(10, 0))
        self.pin_entry = ctk.CTkEntry(frame, width=250, placeholder_text="Enter PIN", show='*')
        self.pin_entry.pack(pady=5)

        ctk.CTkButton(frame, text="Login", command=self.handle_login, width=250).pack(pady=20)

        return frame

    def handle_login(self):
        acc_no = self.acc_no_entry.get()
        pin = self.pin_entry.get()

        if not acc_no or not pin:
            messagebox.showerror("Error", "Account No and PIN cannot be empty.")
            return

        account_data = self.db_manager.login_account(acc_no, pin)

        if account_data:
            self.current_account = account_data
            messagebox.showinfo("Success", f"Welcome, {account_data['Name']}!")
            self.show_dashboard()
        else:
            messagebox.showerror("Error", "Invalid Account No or PIN.")

    # ===================================
    # === B. Dashboard Frame Creation ===
    # ===================================

    def create_dashboard_frame(self, parent):
        frame = ctk.CTkFrame(parent, corner_radius=10)

        self.dashboard_title = ctk.CTkLabel(frame, text="", font=ctk.CTkFont(size=18, weight="bold"))
        self.dashboard_title.pack(pady=(30, 10))

        self.balance_label = ctk.CTkLabel(frame, text="Balance: Rs.0.00", font=ctk.CTkFont(size=16))
        self.balance_label.pack(pady=10)

        ctk.CTkLabel(frame, text="--- Transaction Area ---", text_color="gray").pack(fill='x', padx=50, pady=5)

        self.amount_entry = ctk.CTkEntry(frame, width=250, placeholder_text="Enter Amount (Rs.)")
        self.amount_entry.pack(pady=10)

        # Transaction Buttons
        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
        btn_frame.pack(pady=10)

        ctk.CTkButton(btn_frame, text="Deposit",
                      command=lambda: self.handle_transaction('deposit')).grid(row=0, column=0, padx=10)
        ctk.CTkButton(btn_frame, text="Withdraw",
                      command=lambda: self.handle_transaction('withdraw')).grid(row=0, column=1, padx=10)

        # Utility Buttons
        utility_frame = ctk.CTkFrame(frame, fg_color="transparent")
        utility_frame.pack(pady=20)

        ctk.CTkButton(utility_frame, text="Show Details",
                      command=self.show_details, fg_color="darkgreen", hover_color="#045000").grid(row=0, column=0, padx=10)

        ctk.CTkButton(utility_frame, text="Update Profile",
                      command=self.open_update_profile, fg_color="#3366cc", hover_color="#204080").grid(row=0, column=1, padx=10)

        ctk.CTkButton(frame, text="Logout",
                      command=self.handle_logout, fg_color="red", hover_color="#800000").pack(pady=10)

        return frame

    def show_dashboard(self):
        if self.current_account:
            name = self.current_account['Name']
            balance = self.current_account['Balance']

            self.dashboard_title.configure(text=f"Hello, {name}!")
            self.balance_label.configure(text=f"Current Balance: Rs.{balance:.2f}")
            self.amount_entry.delete(0, 'end')
            self.show_frame(self.dashboard_frame)

    # =================================
    # === C. Core Banking Features  ===
    # =================================

    def handle_transaction(self, type):
        if not self.current_account: return
        try:
            amount_str = self.amount_entry.get()
            if not amount_str:
                 messagebox.showerror("Error", "Please enter an amount.")
                 return
            amount = float(amount_str)
            if amount <= 0:
                messagebox.showerror("Error", "Amount must be positive.")
                return
        except ValueError:
            messagebox.showerror("Error", "Invalid amount entered.")
            return

        current_balance = float(self.current_account['Balance'])
        acc_no = self.current_account['Account_No']
        new_balance = current_balance

        if type == 'deposit':
            new_balance += amount
            success_msg = f"Deposit successful! Rs.{amount:.2f} added."
        elif type == 'withdraw':
            if amount > current_balance:
                messagebox.showerror("Error", "Insufficient balance.")
                return
            new_balance -= amount
            success_msg = f"Withdrawal successful! Rs.{amount:.2f} taken."
        else:
            return

        if self.db_manager.update_balance(acc_no, new_balance):
            self.current_account['Balance'] = new_balance
            messagebox.showinfo("Success", success_msg)
            self.show_dashboard()
        else:
            messagebox.showerror("DB Error", "Failed to update balance in the database.")

    def show_details(self):
        if not self.current_account: return

        details = self.db_manager.get_account_details(self.current_account['Account_No'])

        if details:
            details_text = (
                f"**Account Details**\n\n"
                f"Name: {details.get('Name')}\n"
                f"Account No: {details.get('Account_No')}\n"
                f"Balance: Rs.{details.get('Balance'):.2f}\n"
                f"Address: {details.get('Address')}\n"
                f"Contact No: {details.get('Contact')}"
            )
            messagebox.showinfo("Account Details", details_text)
        else:
            messagebox.showerror("Error", "Could not retrieve account details.")

    def handle_logout(self):
        self.current_account = None
        self.acc_no_entry.delete(0, 'end')
        self.pin_entry.delete(0, 'end')
        messagebox.showinfo("Logout", "You have been logged out successfully.")
        self.show_frame(self.login_frame)

    # ===================================
    # === D. Update Profile Feature   ===
    # ===================================

    def create_update_profile_frame(self, parent):
        frame = ctk.CTkFrame(parent, corner_radius=10)

        ctk.CTkLabel(frame, text="Update Profile Data", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)

        # PIN
        ctk.CTkLabel(frame, text="New PIN (4 Digits):").pack(pady=(10, 0))
        self.update_pin_entry = ctk.CTkEntry(frame, width=250, placeholder_text="Leave blank to keep current PIN", show='*')
        self.update_pin_entry.pack(pady=5)

        # Contact
        ctk.CTkLabel(frame, text="New Contact No:").pack(pady=(10, 0))
        self.update_contact_entry = ctk.CTkEntry(frame, width=250, placeholder_text="New Contact Number")
        self.update_contact_entry.pack(pady=5)

        # Address
        ctk.CTkLabel(frame, text="New Address (max 30 chars):").pack(pady=(10, 0))
        self.update_address_entry = ctk.CTkEntry(frame, width=250, placeholder_text="New Address")
        self.update_address_entry.pack(pady=5)

        ctk.CTkButton(frame, text="Save Changes", command=self.handle_profile_update, width=250).pack(pady=30)
        ctk.CTkButton(frame, text="Back to Dashboard", command=self.show_dashboard, width=250, fg_color="gray").pack(pady=10)

        return frame

    def open_update_profile(self):
        if not self.current_account: return

        details = self.db_manager.get_account_details(self.current_account['Account_No'])

        if details:
            self.update_pin_entry.delete(0, 'end')
            self.update_contact_entry.delete(0, 'end')
            self.update_contact_entry.insert(0, details['Contact'])
            self.update_address_entry.delete(0, 'end')
            self.update_address_entry.insert(0, details['Address'])
            self._current_pin_for_update = details['Pin']
            self.show_frame(self.update_profile_frame)
        else:
            messagebox.showerror("Error", "Could not fetch current profile data.")

    def handle_profile_update(self):
        if not self.current_account: return

        acc_no = self.current_account['Account_No']
        new_address = self.update_address_entry.get().strip()
        new_contact = self.update_contact_entry.get().strip()
        new_pin = self.update_pin_entry.get().strip()

        if not new_address or not new_contact:
            messagebox.showerror("Error", "Address and Contact Number cannot be empty.")
            return

        if len(new_address) > 30:
            messagebox.showerror("Error", "Address cannot exceed 30 characters.")
            return

        if new_pin:
            if not new_pin.isdigit() or len(new_pin) != 4:
                messagebox.showerror("Error", "PIN must be exactly 4 digits.")
                return
        else:
            new_pin = self._current_pin_for_update # Use the stored current PIN

        if self.db_manager.update_account_data(acc_no, new_pin, new_contact, new_address):
            messagebox.showinfo("Success", "Profile data updated successfully!")

            # Update the in-memory account data
            self.current_account['Pin'] = new_pin
            self.current_account['Contact'] = new_contact
            self.current_account['Address'] = new_address
            self.show_dashboard()
        else:
            messagebox.showerror("DB Error", "Failed to update profile data in the database.")


# --- Main execution block ---
if __name__ == '__main__':
   
    
    app = BankApp()
    app.mainloop()