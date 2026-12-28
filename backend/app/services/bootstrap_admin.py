from getpass import getpass

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import User
from app.services.auth_service import hash_password

def main():
    db = SessionLocal()

    try:
        existing_user = db.scalar(select(User.id).limit(1))

        if existing_user is not None:
            print("Bootstrap refused: users already exist.")
            return

        username = input("Admin username: ").strip()

        if not username or len(username) > 100:
            print("Invalid username.")
            return

        password = getpass("Admin password: ")
        confirmation = getpass("Confirm password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirmation:
            print("Passwords do not match.")
            return

        admin = User(
            username=username,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )

        db.add(admin)
        db.commit()

        print("Initial Admin created successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

if __name__ == "__main__":
    main()
