from getpass import getpass

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import User
from app.services.auth_service import hash_password

def main():
    username = input("Admin username: ").strip()

    if not username:
        print("Username cannot be empty.")
        return

    password = getpass("Admin password: ")
    confirm = getpass("Confirm password: ")

    if len(password) < 12:
        print("Password must be at least 12 characters.")
        return

    if password != confirm:
        print("Passwords do not match.")
        return

    db = SessionLocal()

    try:
        existing = db.scalar(
            select(User).where(User.username == username)
        )

        if existing:
            print("This username already exists. No changes made.")
            return

        user = User(
            username=username,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )

        db.add(user)
        db.commit()

        print(f"Admin user '{username}' created successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

if __name__ == "__main__":
    main()
