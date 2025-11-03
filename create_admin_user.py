#!/usr/bin/env python3
"""
Script to create admin user for the system
"""

import os
import sys
from werkzeug.security import generate_password_hash

# Add the current directory to the Python path
sys.path.insert(0, os.getcwd())


def create_admin_user():
    """Create an admin user in the database"""
    try:
        # Import necessary modules
        from app import app, db
        from models import User

        with app.app_context():
            # Check if users already exist
            existing_users = User.query.all()
            if existing_users:
                print(f"Found {len(existing_users)} existing users:")
                for user in existing_users:
                    print(f"  - {user.username} ({user.email})")
                print("\nNo need to create admin user - users already exist.")
                return True

            # Create admin user
            admin_user = User(
                username="admin",
                email="admin@bdnhost.net",
                full_name="מנהל מערכת",
                is_admin=True,
                is_active=True,
            )

            # Set password
            admin_user.set_password("admin123")

            # Add to database
            db.session.add(admin_user)
            db.session.commit()

            print("✅ Admin user created successfully!")
            print(f"Username: admin")
            print(f"Email: admin@bdnhost.net")
            print(f"Password: admin123")
            print(f"Full Name: מנהל מערכת")
            print(f"Is Admin: True")

            # Verify the user was created
            created_user = User.query.filter_by(username="admin").first()
            if created_user:
                print(
                    f"\n✅ Verification: User ID {created_user.id} created successfully"
                )
                return True
            else:
                print("\n❌ Error: User was not found after creation")
                return False

    except Exception as e:
        print(f"❌ Error creating admin user: {str(e)}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("Creating admin user...")
    success = create_admin_user()
    if success:
        print("\n🎉 Admin user setup completed successfully!")
        print("You can now log in with:")
        print("  Username: admin")
        print("  Password: admin123")
    else:
        print("\n💥 Failed to create admin user")
        sys.exit(1)
