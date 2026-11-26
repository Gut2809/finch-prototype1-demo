"""Make a salted password hash for the hosted secrets. The password is typed hidden and never printed or saved.
Run:  python tools/make_password_hash.py      then paste the printed line into Streamlit's Secrets box."""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import auth  # noqa: E402

a = getpass.getpass("Choose the demo password (hidden): ")
b = getpass.getpass("Type it again: ")
if a != b or len(a) < 10:
    sys.exit("Passwords differ or are shorter than 10 characters. Nothing was made.")
print("\nPaste this single line into the Secrets box (it is a hash, not the password):\n")
print(f'password_hash = "{auth.make_hash(a)}"')
