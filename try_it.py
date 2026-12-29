"""Test the checker without WhatsApp:  python try_it.py "garlic lowers blood pressure" """
import sys

from app.verify import check

print(check(" ".join(sys.argv[1:]) or "Vitamin C cures the common cold"))
