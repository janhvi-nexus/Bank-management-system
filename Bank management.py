from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation
from getpass import getpass
import datetime, hashlib, hmac, json, os, secrets, shutil, time, uuid

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bank_data.json")
MAX_AMOUNT = Decimal("10000000")


def hash_pin(pin, salt=None):
    salt = salt or os.urandom(16).hex()
    key = hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 100_000)
    return f"{salt}${key.hex()}"


def read_amount():
    try:
        amount = Decimal(input("Enter amount: ").strip())
        if amount.is_finite() and 0 < amount <= MAX_AMOUNT and amount == amount.quantize(Decimal("0.01")):
            return amount
    except InvalidOperation:
        pass
    raise ValueError("Invalid amount.")


def ask(prompt, valid, reader=None):
    value = (reader or input)(prompt).strip()
    if not valid(value):
        raise ValueError("Invalid input.")
    return value


def is_digits(length):
    return lambda v: v.isascii() and v.isdigit() and len(v) == length


def new_pin():
    pin = ask("Create 4-digit PIN: ", is_digits(4), getpass)
    ask("Confirm PIN: ", lambda v: v == pin, getpass)
    return hash_pin(pin)


class Account(ABC):                                   # Abstraction
    def __init__(self, name, age, phone, account_number, balance, pin_hash,
                 transactions=None, failed_attempts=0, locked_until=0):
        self.name, self.age, self.phone = name, age, phone
        self.account_number = account_number
        self.__balance = Decimal(str(balance))        # Encapsulation
        self.__pin_hash = pin_hash
        self.transactions = transactions or []
        self.failed_attempts, self.locked_until = failed_attempts, locked_until

    @property
    @abstractmethod
    def minimum_balance(self):
        """Each account type sets its own limit."""

    @property
    def balance(self):
        return self.__balance

    def check_pin(self, pin):
        salt = self.__pin_hash.split("$")[0]
        return hmac.compare_digest(hash_pin(pin, salt), self.__pin_hash)

    def set_pin(self, pin_hash):
        self.__pin_hash = pin_hash

    def _record(self, kind, amount, other):
        self.transactions.append({
            "transaction_id": uuid.uuid4().hex[:12].upper(), "type": kind,
            "amount": str(amount), "balance_after": str(self.__balance),
            "other_account": other,
            "date_time": datetime.datetime.now().astimezone().isoformat(timespec="seconds")})

    def deposit(self, amount, kind="Deposit", other=None):
        self.__balance += amount
        self._record(kind, amount, other)

    def withdraw(self, amount, kind="Withdrawal", other=None):
        if self.__balance - amount < self.minimum_balance:   # Polymorphism
            raise ValueError(f"Balance cannot go below Rs. {self.minimum_balance}.")
        self.__balance -= amount
        self._record(kind, amount, other)

    def to_dict(self):
        return {"name": self.name, "age": self.age, "phone": self.phone,
                "account_number": self.account_number, "balance": str(self.__balance),
                "pin_hash": self.__pin_hash, "account_type": type(self).__name__,
                "transactions": self.transactions,
                "failed_attempts": self.failed_attempts, "locked_until": self.locked_until}


class SavingsAccount(Account):                        # Inheritance
    minimum_balance = Decimal("500")


class CurrentAccount(Account):
    minimum_balance = Decimal("-5000")


class Bank:
    TYPES = {"SavingsAccount": SavingsAccount, "CurrentAccount": CurrentAccount}

    def __init__(self, file_name=DATA_FILE):
        self.file_name = file_name
        self.accounts = {}                            # account number -> Account
        if not os.path.exists(file_name):
            return
        with open(file_name, encoding="utf-8") as file:
            for item in json.load(file):
                kind = self.TYPES[item.pop("account_type")]
                if "pin" in item:                     # convert old plain PIN
                    item["pin_hash"] = hash_pin(item.pop("pin"))
                self.accounts[item["account_number"]] = kind(**item)

    def save(self):
        temp = self.file_name + ".tmp"
        with open(temp, "w", encoding="utf-8") as file:
            json.dump([a.to_dict() for a in self.accounts.values()], file, indent=4)
        if os.path.exists(self.file_name):
            shutil.copy2(self.file_name, self.file_name + ".bak")
        os.replace(temp, self.file_name)

    def find(self, prompt="Account number: "):
        account = self.accounts.get(input(prompt).strip())
        if account is None:
            raise ValueError("Account not found.")
        return account

    def login(self):
        account = self.find()
        if time.time() < account.locked_until:
            raise ValueError("Account locked. Try again later.")
        correct = account.check_pin(getpass("PIN: "))
        account.failed_attempts = 0 if correct else account.failed_attempts + 1
        if account.failed_attempts >= 3:
            account.failed_attempts, account.locked_until = 0, time.time() + 300
        self.save()
        if not correct:
            raise ValueError("Incorrect PIN.")
        return account

    def create_account(self):
        name = ask("Name: ", lambda v: any(c.isalpha() for c in v))
        age = int(ask("Age: ", lambda v: v.isdecimal() and 18 <= int(v) <= 120))
        used = {a.phone for a in self.accounts.values()}
        phone = ask("Phone (10 digits): ", lambda v: is_digits(10)(v) and v not in used)
        choice = ask("1. Savings  2. Current: ", lambda v: v in ("1", "2"))
        print("Minimum initial deposit is Rs. 500.")
        amount = read_amount()
        if amount < 500:
            raise ValueError("Deposit too small.")
        pin_hash = new_pin()
        number = str(secrets.randbelow(9_000_000_000) + 1_000_000_000)
        while number in self.accounts:
            number = str(secrets.randbelow(9_000_000_000) + 1_000_000_000)
        account = (SavingsAccount if choice == "1" else CurrentAccount)(
            name, age, phone, number, 0, pin_hash)
        account.deposit(amount, "Initial Deposit")
        self.accounts[number] = account
        self.save()
        print("Account created. Number:", number)

    def deposit_money(self):
        self.login().deposit(read_amount())
        self.save()
        print("Deposit successful.")

    def withdraw_money(self):
        self.login().withdraw(read_amount())
        self.save()
        print("Withdrawal successful.")

    def check_balance(self):
        print(f"Balance: Rs. {self.login().balance:,.2f}")

    def transfer_money(self):
        sender = self.login()
        receiver = self.find("Receiver account number: ")
        if sender is receiver:
            raise ValueError("Cannot transfer to the same account.")
        amount = read_amount()
        sender.withdraw(amount, "Transfer Sent", receiver.account_number)
        receiver.deposit(amount, "Transfer Received", sender.account_number)
        self.save()
        print("Transfer successful.")

    def view_details(self):
        a = self.login()
        print(f"Name: {a.name}\nAge: {a.age}\nPhone: {a.phone}\n"
              f"Type: {type(a).__name__}\nBalance: Rs. {a.balance:,.2f}")

    def history(self):
        for t in self.login().transactions:
            print(" | ".join(str(t[k]) for k in
                  ("date_time", "type", "amount", "balance_after", "other_account", "transaction_id")
                  if t.get(k)))

    def close_account(self):
        account = self.login()
        if account.balance < 0:
            raise ValueError("Repay the overdraft first.")
        if input("Type YES to close: ").strip() == "YES":
            del self.accounts[account.account_number]
            self.save()
            print(f"Account closed. Amount returned: Rs. {account.balance:,.2f}")

    def change_pin(self):
        account = self.login()
        account.set_pin(new_pin())
        self.save()
        print("PIN changed.")

    def main_menu(self):
        actions = [self.create_account, self.deposit_money, self.withdraw_money,
                   self.check_balance, self.transfer_money, self.view_details,
                   self.history, self.close_account, self.change_pin]
        menu = ("\n1.Create  2.Deposit  3.Withdraw  4.Balance  5.Transfer\n"
                "6.Details  7.History  8.Close  9.Change PIN  0.Exit\nChoice: ")
        while (choice := input(menu).strip()) != "0":
            try:
                if choice not in [str(i) for i in range(1, 10)]:
                    raise ValueError("Invalid choice.")
                actions[int(choice) - 1]()
            except ValueError as error:
                print(error)


if __name__ == "__main__":
    try:
        Bank().main_menu()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram closed.")
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as error:
        print("Program stopped:", error)
